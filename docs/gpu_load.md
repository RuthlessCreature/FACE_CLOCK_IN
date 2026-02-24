# GPU Load Estimation

Let:
  S = number of streams
  F = FPS per stream for inference
  T = average inference time per frame (seconds)
  C = GPU capacity in FPS (measured benchmark)

Then:
  GPU utilization ≈ S * F * T
  or
  GPU utilization ≈ (S * F) / C

Example:
  If a GPU can do 500 FPS and you run 12 streams at 10 FPS:
  utilization = 120 / 500 = 24%

Measure T or C on the target GPU using a short benchmark with InsightFace + DeepSort.
