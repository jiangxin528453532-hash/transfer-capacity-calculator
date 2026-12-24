# Transfer Capacity Calculator

An offline Python CLI for estimating how long a file transfer might take, or
how much data can fit in a time window. It does not measure network speeds,
contact endpoints, store results, or recommend vendors.

Requires Python 3.10+; no third-party dependencies.

## Quick start

```sh
python3 transfer_capacity.py time "1 GB" --rate "100 Mbps"
python3 transfer_capacity.py capacity "10 min" --rate "8 Mbps" --utilization 75
python3 transfer_capacity.py time "4 GiB" --rate "100 Mbps" --utilization 85 --json
```

First example: 1,000,000,000 bytes at 12,500,000 bytes/s = 80 seconds.
Second example: 600 s × 1,000,000 bytes/s × 75% = 450,000,000 bytes.

Quote quantities that include spaces. Inputs use case-sensitive units:
- Data: B, kB, MB, GB, TB (decimal); KiB, MiB, GiB, TiB (binary).
- Rate: bps, kbps, Mbps, Gbps; Kibps, Mibps, Gibps; and all data units followed by /s.
- Duration: s, min, h, d.
- Utilization: a decimal percentage above zero and up to 100; default 100.

Formula: effective bytes/s = stated bandwidth × utilization / 100, converting
bits to bytes (eight bits per byte). Time = payload bytes / effective rate.
Capacity = time × effective rate. Arithmetic is rational and exact. Display
rounds half-up to three or six decimal places; whole seconds round up, and
whole bytes round down. Decimal quantities may contain up to 30 digits before
the decimal and 15 after; no exponents or thousands separators.

The estimates assume constant effective throughput. They do not model changing
congestion, protocol overhead, packet loss, disk speed, startup costs, etc.
Utilization is a user-provided scenario, not a measured statistic.

```sh
python3 -m unittest discover -s tests -v
```

## 中文说明

一个离线文件传输时长与容量换算工具。可用于规划备份窗口、估算文件上传时间，
或计算指定时段可传输的数据量；不会探测网络，也不会访问外部服务。

```sh
python3 transfer_capacity.py time "1 GB" --rate "100 Mbps"
python3 transfer_capacity.py capacity "10 min" --rate "8 Mbps" --utilization 75
```

- GB 是十进制单位，GiB 是二进制单位；Mbps 与 MB/s 也不同。
- time 计算时长；capacity 计算指定时段的数据量。
- --utilization 指定实际有效吞吐量占标称速率的百分比（大于 0、最多 100）。
- --json 提供便于程序读取的输出，显示小数为字符串，整秒和整字节为整数。
- 内部以有理数精确计算，小数显示采用四舍五入；整秒向上取整，完整字节向下取整。
- 假定吞吐量保持恒定，结果仅为估算，不代表真实网络速度。

仅依赖 Python 3.10+ 标准库。MIT 许可证，详见 LICENSE。
