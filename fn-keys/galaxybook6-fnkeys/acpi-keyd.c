/*
 * galaxybook6 acpi-keyd: waits for the ACPI events of Samsung SCAI on netlink (genl "acpi_event") and starts
 * galaxybook6-fnkey. No root, no polling: the process sleeps in recv().
 *   0x85  Fn+F10 (microphone) -> galaxybook6-fnkey mic toggle
 *   0x6f  Fn+F11 (camera)     -> galaxybook6-fnkey cam toggle
 */
#include <errno.h>
#include <linux/genetlink.h>
#include <linux/netlink.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#define ACTION "/usr/bin/galaxybook6-fnkey"
#define ATTR_EVENT 1            /* ACPI_GENL_ATTR_EVENT */
#define NLA_OK(a, rem) ((rem) >= (int)sizeof(struct nlattr) && (a)->nla_len >= sizeof(struct nlattr) && (a)->nla_len <= (rem))
#define NLA_NEXT(a, rem) ((rem) -= NLA_ALIGN((a)->nla_len), (struct nlattr *)((char *)(a) + NLA_ALIGN((a)->nla_len)))
#define NLA_DATA(a) ((void *)((char *)(a) + NLA_HDRLEN))

struct acpi_genl_event {        /* include/acpi/acpi_bus.h + drivers/acpi/event.c */
	char device_class[20];
	char bus_id[15];
	uint32_t type;
	uint32_t data;
};

extern char **environ;

static void run(const char *what)
{
	char *argv[] = { ACTION, (char *)what, "toggle", NULL };
	pid_t pid;
	if (posix_spawn(&pid, ACTION, NULL, NULL, argv, environ) != 0)
		perror("posix_spawn");
}

static int resolve(int fd, int *family, uint32_t *group)
{
	struct { struct nlmsghdr n; struct genlmsghdr g; char buf[64]; } req = {0};
	static char resp[8192];
	struct nlattr *a = (struct nlattr *)req.buf;
	const char *name = "acpi_event";

	a->nla_type = CTRL_ATTR_FAMILY_NAME;
	a->nla_len = NLA_HDRLEN + strlen(name) + 1;
	memcpy(NLA_DATA(a), name, strlen(name) + 1);
	req.n.nlmsg_len = NLMSG_LENGTH(GENL_HDRLEN) + NLA_ALIGN(a->nla_len);
	req.n.nlmsg_type = GENL_ID_CTRL;
	req.n.nlmsg_flags = NLM_F_REQUEST;
	req.g.cmd = CTRL_CMD_GETFAMILY;
	req.g.version = 1;
	if (send(fd, &req, req.n.nlmsg_len, 0) < 0)
		return -1;
	int len = recv(fd, resp, sizeof(resp), 0);
	struct nlmsghdr *n = (struct nlmsghdr *)resp;
	if (len < 0 || !NLMSG_OK(n, (unsigned)len) || n->nlmsg_type == NLMSG_ERROR)
		return -1;
	int rem = n->nlmsg_len - NLMSG_LENGTH(GENL_HDRLEN);
	*family = -1; *group = 0;
	for (a = (struct nlattr *)((char *)NLMSG_DATA(n) + GENL_HDRLEN); NLA_OK(a, rem); a = NLA_NEXT(a, rem)) {
		if (a->nla_type == CTRL_ATTR_FAMILY_ID)
			*family = *(uint16_t *)NLA_DATA(a);
		if ((a->nla_type & NLA_TYPE_MASK) == CTRL_ATTR_MCAST_GROUPS) {
			int r1 = a->nla_len - NLA_HDRLEN;
			for (struct nlattr *g = NLA_DATA(a); NLA_OK(g, r1); g = NLA_NEXT(g, r1)) {
				int r2 = g->nla_len - NLA_HDRLEN;
				uint32_t id = 0; const char *gn = "";
				for (struct nlattr *f = NLA_DATA(g); NLA_OK(f, r2); f = NLA_NEXT(f, r2)) {
					if (f->nla_type == CTRL_ATTR_MCAST_GRP_ID) id = *(uint32_t *)NLA_DATA(f);
					if (f->nla_type == CTRL_ATTR_MCAST_GRP_NAME) gn = NLA_DATA(f);
				}
				if (!strcmp(gn, "acpi_mc_group"))
					*group = id;
			}
		}
	}
	return (*family >= 0 && *group) ? 0 : -1;
}

int main(void)
{
	signal(SIGCHLD, SIG_IGN);          /* no zombie children */
	int fd = socket(AF_NETLINK, SOCK_RAW | SOCK_CLOEXEC, NETLINK_GENERIC);
	struct sockaddr_nl sa = { .nl_family = AF_NETLINK };
	int family; uint32_t group;
	if (fd < 0 || bind(fd, (struct sockaddr *)&sa, sizeof(sa)) < 0 || resolve(fd, &family, &group) < 0) {
		fprintf(stderr, "acpi_event netlink is unavailable: %s\n", strerror(errno));
		return 1;
	}
	if (setsockopt(fd, SOL_NETLINK, NETLINK_ADD_MEMBERSHIP, &group, sizeof(group)) < 0) {
		perror("NETLINK_ADD_MEMBERSHIP");
		return 1;
	}
	fprintf(stderr, "listening to ACPI (family %d, group %u)\n", family, group);

	static char buf[8192];
	struct timespec last[2] = {0};
	for (;;) {
		int len = recv(fd, buf, sizeof(buf), 0);
		if (len < 0) {
			if (errno == EINTR || errno == ENOBUFS) continue;
			perror("recv");
			return 1;
		}
		for (struct nlmsghdr *n = (struct nlmsghdr *)buf; NLMSG_OK(n, (unsigned)len); n = NLMSG_NEXT(n, len)) {
			if (n->nlmsg_type != family) continue;
			int rem = n->nlmsg_len - NLMSG_LENGTH(GENL_HDRLEN);
			for (struct nlattr *a = (struct nlattr *)((char *)NLMSG_DATA(n) + GENL_HDRLEN); NLA_OK(a, rem); a = NLA_NEXT(a, rem)) {
				if (a->nla_type != ATTR_EVENT || a->nla_len < NLA_HDRLEN + sizeof(struct acpi_genl_event)) continue;
				struct acpi_genl_event *e = NLA_DATA(a);
				if (strncmp(e->device_class, "samsung-galaxybook", sizeof(e->device_class))) continue;
				int k = e->type == 0x85 ? 0 : e->type == 0x6f ? 1 : -1;
				if (k < 0) continue;
				struct timespec now;
				clock_gettime(CLOCK_MONOTONIC, &now);
				long ms = (now.tv_sec - last[k].tv_sec) * 1000 + (now.tv_nsec - last[k].tv_nsec) / 1000000;
				if (ms < 250) continue;            /* key bounce */
				last[k] = now;
				run(k == 0 ? "mic" : "cam");
			}
		}
	}
}
