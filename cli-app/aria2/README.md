# aria2 证书续期

运行 `register-certificate-task.ps1` 注册计划任务；如果覆盖已有任务时提示拒绝访问，可用管理员权限运行注册脚本。任务在用户登录期间，以普通权限于每月 1 日和 15 日 10:00 检查证书；错过计划时间时会补运行。任务通过 Ubuntu 中的 Certbot 续期，并在证书变化时更新 `aria2.pfx`。

更新 PFX 后需要手动重启服务，aria2 才会加载新证书：

```powershell
sudo nssm restart aria2
```

可在任务计划程序中查看 `aria2 certificate renewal` 的上次运行结果，或用 `Get-PfxCertificate ./aria2.pfx` 查看 PFX 的有效期。
