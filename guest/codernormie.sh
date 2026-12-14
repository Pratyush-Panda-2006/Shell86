#!/bin/sh
clear
printf '\033[1;36m'
cat <<'BANNER'
  +-------------------------------------------------------------+
  |  CODERNORMIE // BROWSER PC                                   |
  |  A real Linux guest running inside this tab.                 |
  +-------------------------------------------------------------+
BANNER
printf '\033[0m\n'
echo 'Try help, ps, uname, or shell. Reboot resets this guest.'
while true; do
    printf '\n\033[1;36mguest@browser\033[0m > '
    if ! IFS= read -r cmd; then exit 0; fi
    case "$cmd" in
        help) echo 'ps  |  uname  |  mem  |  uptime  |  about  |  shell  |  clear' ;;
        ps) ps ;;
        uname|'uname -a') uname -a ;;
        mem) free -m ;;
        uptime) uptime ;;
        about) echo "HTML -> v86/WebAssembly -> emulated x86 -> Linux -> this app." ;;
        shell) echo "BusyBox shell. Type exit to return to this app."; /bin/sh -i ;;
        clear) clear ;;
        '') ;;
        *) printf 'Unknown command: %s\nType help or shell.\n' "$cmd" ;;
    esac
done
