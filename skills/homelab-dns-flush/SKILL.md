---
name: homelab-dns-flush
description: 公网 DNS 已有 Homelab 子域名记录、家中 DNS 仍返回 NXDOMAIN 或旧地址时，刷新 MerlinClash DNS 缓存。
---

在家庭局域网运行，需要 `dig` 和 `curl`。脚本确认公网已有记录、内网结果不一致后才登录刷新，并复查内网结果。

```bash
./scripts/flush-dns.sh oh-my-cpa.home.kokomi.site AAAA  # IPv4 用 A
```

凭据可在终端输入。代用户运行时，通过私密输入索取凭据，再将 `ASUS_USER` 和 `ASUS_PASS` 传给脚本。登录表单沿用 [subconverter](D:/GitHub/subconverter/scripts/apply_merlinclash.js)。
