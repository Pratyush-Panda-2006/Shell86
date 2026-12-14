CODERNORMIE / BROWSER PC LAB

Windows: extract this folder, then run START-WINDOWS.cmd.
macOS or Linux: open a terminal here and run python3 setup.py.
Python 3 and internet access are needed for the first launch.

Open http://127.0.0.1:8766/ on the same computer, click Boot Linux,
and wait for LINUX ONLINE. Run uname, ps, or uptime in Guest input.
Ctrl+C in the host launcher stops only the file server.

Edit guest/codernormie.sh to change the guest terminal. Restart the
Python launcher, reload the page, and boot again after an edit.

The emulator and BIOS files come from v86 (github.com/copy/v86),
the kernel from the v86 demo, and BusyBox from the Debian archive.
The source ZIP does not bundle those third-party binaries.
