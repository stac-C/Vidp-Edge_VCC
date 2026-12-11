#!/usr/bin/env bash
sudo bpftrace -e 'kprobe:tcp_sendmsg { @octets_envoyes[comm] = sum(arg2); } interval:s:5 { exit(); }'
