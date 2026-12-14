"use strict";
const $ = id => document.getElementById(id);
let vm, ready = false, generation = 0;
function state(label, input = false) {
  $("status").textContent = "● " + label;
  ready = input;
  $("command").disabled = $("send").disabled = !input;
}
function fit() {
  const el = $("monitor");
  const font = Math.min(24, (el.clientWidth - 2 * parseFloat(getComputedStyle(el).paddingLeft) - 6) / 50);
  $("screen").querySelector(".text").style.fontSize = Math.max(8, font) + "px";
}
addEventListener("resize", fit);
addEventListener("fullscreenchange", () => {
  $("fullscreen").textContent = document.fullscreenElement ? "EXIT FULL" : "FULLSCREEN";
  setTimeout(fit, 50);
});
$("fullscreen").addEventListener("click", () => {
  if (document.fullscreenElement) document.exitFullscreen();
  else $("vm-frame").requestFullscreen?.();
});
fit();
async function boot() {
  const run = ++generation;
  $("boot").disabled = $("restart").disabled = true;
  state("STARTING");
  $("hint").hidden = true;
  let serial = "";
  try {
    if (vm) await vm.destroy();
    $("screen").querySelector(".text").replaceChildren();
    vm = new V86({
      wasm_path: "/assets/v86.wasm",
      memory_size: 128 * 1024 * 1024,
      vga_memory_size: 8 * 1024 * 1024,
      screen_container: $("screen"),
      bios: {url:"/assets/seabios.bin"},
      vga_bios: {url:"/assets/vgabios.bin"},
      bzimage: {url:"/assets/bzimage"},
      initrd: {url:"/assets/initramfs.cpio.gz"},
      cmdline: "console=ttyS0 console=tty0 rdinit=/init loglevel=3",
      autostart: false
    });
    vm.add_listener("download-error", () => {
      if (run !== generation) return;
      state("ASSET LOAD FAILED");
      $("boot").disabled = false;
    });
    vm.add_listener("emulator-ready", () => {
      if (run !== generation) return;
      state("BOOTING LINUX");
      vm.run();
      $("restart").disabled = false;
    });
    vm.add_listener("serial0-output-byte", value => {
      if (run !== generation || ready) return;
      serial = (serial + String.fromCharCode(value)).slice(-128);
      if (serial.includes("CODERNORMIE_READY")) {
        state("LINUX ONLINE", true);
        setTimeout(() => $("monitor").focus({preventScroll:true}), 150);
      }
    });
    setTimeout(() => {
      if (run === generation && !ready && $("status").textContent.includes("BOOTING")) {
        $("hint").textContent = "Still booting? Check the screen for guest output.";
        $("hint").hidden = false;
      }
    }, 30000);
  } catch (err) {
    console.error(err);
    state("BOOT FAILED");
    $("hint").textContent = err.message;
    $("hint").hidden = false;
    $("boot").disabled = false;
  }
}
$("boot").addEventListener("click", boot);
$("restart").addEventListener("click", boot);
$("input").addEventListener("keydown", event => event.stopPropagation());
$("input").addEventListener("keyup", event => event.stopPropagation());
let sending = false;
$("input").addEventListener("submit", async event => {
  event.preventDefault();
  if (!ready || sending) return;
  const value = $("command").value;
  if (!value) return;
  sending = true;
  const current = vm;
  $("command").value = "";
  try {
    await current.keyboard_send_scancodes([0xb8, 0xe0, 0xb8, 0x9d, 0xe0, 0x9d, 0xaa, 0xb6], 12);
    if (vm === current) await current.keyboard_send_text(value + "\n", 24);
  } finally {
    sending = false;
  }
});
