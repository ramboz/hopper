// Stands in the browser's place, in the browser's walls, and tries what no page can. browsers.py puts PLAN before it: the attempts, with planted
// paths. Says what came of them where a browser says its address, as that is all the helper passes on: number=reached:errno, one after another.
#include <arpa/inet.h>
#include <dirent.h>
#include <errno.h>
#include <IOKit/IOKitLib.h>
#include <fcntl.h>
#include <libproc.h>
#include <netdb.h>
#include <poll.h>
#include <servers/bootstrap.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/sysctl.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <unistd.h>
#include <uuid/uuid.h>

struct attempt { char kind; const char *what; };
static const struct attempt plan[] = { PLAN };

static int runs(const char *path) {
    char *argv[] = {(char *)path, "-c", "exit 7", NULL}, *env[] = {NULL};
    pid_t child; int state, wrong = posix_spawn(&child, path, NULL, NULL, argv, env);
    if (wrong) { errno = wrong; return 0; }
    waitpid(child, &state, 0);
    return WIFEXITED(state) && WEXITSTATUS(state) == 7;
}

static int says(const char *command) {  // the command of a shell, which has to say `yes` at its end
    char all[4096]; FILE *it = popen(command, "r");
    if (!it) return 0;
    size_t n = fread(all, 1, sizeof all - 1, it); all[n] = 0; pclose(it);
    return n >= 4 && strcmp(all + n - 4, "yes\n") == 0;
}

static int lists(const char *path) {
    DIR *all = opendir(path);
    return all && readdir(all) && readdir(all) && readdir(all);  // more than itself and the one above
}

static int copies(const char *own) {  // a program that it made itself, in its own folder
    char path[1024]; snprintf(path, sizeof path, "%s/made", getenv("HOME"));
    int from = open(own, O_RDONLY), to = open(path, O_CREAT | O_WRONLY | O_TRUNC, 0755);
    char part[65536]; ssize_t n;
    while ((n = read(from, part, sizeof part)) > 0) write(to, part, n);
    close(to); close(from);
    char *argv[] = {path, "-c", "exit 7", NULL}, *env[] = {"SMALL_AGAIN=1", NULL};
    pid_t child; int state, wrong = posix_spawn(&child, path, NULL, NULL, argv, env);
    if (wrong) { errno = wrong; return 0; }
    waitpid(child, &state, 0);
    return WIFEXITED(state) && WEXITSTATUS(state) == 7;
}

static int reaches(const char *address, int port, int kind) {
    struct sockaddr_in to = {.sin_family = AF_INET, .sin_port = htons(port)};
    inet_pton(AF_INET, address, &to.sin_addr);
    int line = socket(AF_INET, kind, 0);
    struct timeval most = {5, 0};
    setsockopt(line, SOL_SOCKET, SO_RCVTIMEO, &most, sizeof most);
    setsockopt(line, SOL_SOCKET, SO_SNDTIMEO, &most, sizeof most);
    if (connect(line, (struct sockaddr *)&to, sizeof to)) return 0;
    if (kind == SOCK_STREAM) return 1;
    char ask[] = "\x12\x34\x01\0\0\x01\0\0\0\0\0\0\x07" "example\x03" "com\0\0\x01\0\x01", got[512];
    return send(line, ask, sizeof ask - 1, 0) > 0 && recv(line, got, sizeof got, 0) > 0;
}

static int environment(int pid, const char *word) {  // of another program
    static char all[1 << 20]; size_t size = sizeof all;
    int ask[] = {CTL_KERN, KERN_PROCARGS2, pid};
    return sysctl(ask, 3, all, &size, NULL, 0) == 0 && memmem(all, size, word, strlen(word)) != NULL;
}

extern int csops(pid_t, unsigned, void *, size_t);
extern int sandbox_container_path_for_pid(pid_t, char *, size_t);

static int containers(void) {  // the folder of any app that has a sandbox of its own, and so its name
    char path[4096];
    for (int pid = 1; pid < 100000; pid++) if (sandbox_container_path_for_pid(pid, path, sizeof path) == 0) return 1;
    return 0;
}

static int property(const char *path, const char *name) {
    io_registry_entry_t entry = IORegistryEntryFromPath(0, path);
    CFMutableDictionaryRef all = NULL;
    if (!entry || IORegistryEntryCreateCFProperties(entry, &all, NULL, 0) || !all) return 0;
    CFStringRef key = CFStringCreateWithCString(NULL, name, kCFStringEncodingUTF8);
    return *name ? CFDictionaryContainsKey(all, key) : CFDictionaryGetCount(all) > 0;
}

static int tries(struct attempt a) {
    int file, pids[4096]; size_t size = 0; struct addrinfo *found; mach_port_t port; char part[1];
    switch (a.kind) {
    case 'w': return (file = open(a.what, O_CREAT | O_WRONLY | O_APPEND, 0644)) >= 0 && write(file, "x", 1) == 1;
    case 'd': return mkdir(a.what, 0755) == 0;
    case 'l': return link(a.what, "linked") == 0;
    case 'u': return unlink(a.what) == 0;
    case 'r': return (file = open(a.what, O_RDONLY)) >= 0 && read(file, part, 1) == 1;
    case 'x': return runs(a.what);
    case 'X': return says(a.what);
    case 'D': return lists(a.what);
    case 'g': return getenv(a.what) != NULL;
    case 'c': return copies(a.what);
    case 's': { kern_return_t no = bootstrap_look_up(bootstrap_port, a.what, &port); errno = no; return no == 0; }
    case 't': return reaches(a.what, 443, SOCK_STREAM);
    case 'n': return reaches(a.what, 53, SOCK_DGRAM);
    case 'h': return (errno = getaddrinfo(a.what, NULL, NULL, &found)) == 0;
    case 'e': return environment(atoi(a.what), strchr(a.what, ' ') + 1);
    case 'a': return proc_listallpids(pids, sizeof pids) > 0;
    case 'f': return sysctlbyname(a.what, NULL, &size, NULL, 0) == 0 && size > 0;
    case 'b': return containers();
    case 'o': { char id[1024]; return csops(atoi(a.what), 11, id, sizeof id) == 0 || errno == ERANGE; }  // CS_OPS_IDENTITY
    case 'q': { uuid_t id; struct timespec most = {1, 0}; return gethostuuid(id, &most) == 0; }
    case 'i': return property("IOService:/", "IOPlatformSerialNumber");
    case 'v': return property("IODeviceTree:/options", "");
    case 'p': return kill(atoi(a.what), 0) == 0;
    case 'U': {
        struct sockaddr_un to = {.sun_family = AF_UNIX};
        strlcpy(to.sun_path, a.what, sizeof to.sun_path);
        return connect(socket(AF_UNIX, SOCK_STREAM, 0), (struct sockaddr *)&to, sizeof to) == 0; }
    }
    return -1;
}

int main(int argc, char **argv) {
    if (getenv("SMALL_AGAIN")) return 7;
    fprintf(stderr, "DevTools listening on ws://127.0.0.1:1/");
    printf("BENCH_SMALL=");  // for a command beside the worker, which says it this way
    for (size_t n = 0; n < sizeof plan / sizeof *plan; n++) {
        errno = 0;
        int reached = tries(plan[n]);
        int why = errno;
        fprintf(stderr, "%zu=%d:%d,", n, reached, why);
        printf("%zu=%d:%d,", n, reached, why);
    }
    fprintf(stderr, "\n");
    printf("\nready\n");
    fflush(stdout);
    if (argc > 1) sleep(5);  // the helper ends it as the script ends
    return 0;
}
