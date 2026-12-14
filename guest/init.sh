#!/bin/sh
export PATH=/bin TERM=linux HOME=/
busybox mount -t proc proc /proc
busybox mount -t sysfs sys /sys
busybox mount -t devtmpfs devtmpfs /dev
busybox --install -s /bin
hostname browser-pc
printf 'CODERNORMIE_READY\n' >/dev/ttyS0
while :; do
    /bin/codernormie
    sleep 1
done
