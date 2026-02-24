# Performance and Capacity Estimation

## Video bitrate estimation (H.264)
Formula:
  bitrate (bps) = width * height * fps * bpp

Typical bpp range for H.264: 0.08 ~ 0.15
Example (8MP 3840x2160 @ 10 FPS, bpp=0.10):
  bitrate ≈ 8.29 Mbps per stream
  12 streams ≈ 99.5 Mbps total

## Storage estimation
Formula:
  storage_per_day = bitrate (bps) / 8 * 86400

Example (8.29 Mbps):
  per stream ≈ 83.4 GiB/day
  12 streams ≈ 1000 GiB/day (~0.98 TiB/day)
  90 days ≈ 90 TiB (binary)

## RAID6 usable capacity
Formula:
  usable = (N - 2) * disk_size

Example:
  12 * 16 TB disks in RAID6 -> usable = (12 - 2) * 16 TB = 160 TB
