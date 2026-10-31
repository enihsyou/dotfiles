# 本文件只在交互式 shell 中加载，向当前的 shell 环境中添加功能

# PoweShell 默认已经加载过了
# Import-Module -Name PSReadLine

# 检测当前 Windows 系统是否处于浅色模式
$themeRegistryPath = "HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Themes\Personalize"
$AppUseLightTheme = ( Get-ItemProperty -Path $themeRegistryPath -ErrorAction SilentlyContinue ).AppsUseLightTheme ?? 0
if ($env:AppUseLightTheme -ne $AppUseLightTheme) {
    $env:AppUseLightTheme = $AppUseLightTheme
    # 在 Codex unelevated sandbox 中有 ACL 限制无法写到用户级别，那么改当前进程就足够了
    # 使用 [Environment]::SetEnvironmentVariable 修改 User 级别的动作单次耗时可能超过 8000ms，这里用非广播的方式
    Set-ItemProperty -Path "HKCU:\Environment" -Name "AppUseLightTheme" -Value $AppUseLightTheme -ErrorAction SilentlyContinue
}
$env:FZF_DEFAULT_OPTS = "--color $( $env:AppUseLightTheme -eq '1' ? 'light' : 'dark' )"

# bootup oh-my-posh
# https://ohmyposh.dev/docs/installation/prompt
# 需要放在 PSReadLine 之后，才能启用 Transient Prompt
#
# version 26.24.0 之后有缓存了，并且内部生成 POSH_SESSION_ID，之前的自建脚本方式失效了
# 所以把魔改部分放在自己的 https://github.com/enihsyou/oh-my-posh/tree/fork 仓库，入口命令保持不变。
#
# 转移到次要磁盘
$env:OMP_CACHE_DIR = $env:TEMP
oh-my-posh init pwsh --config "$HOME\.config\oh-my-posh\enihsyou.omp.toml" | Invoke-Expression

# 使用异步加载模块的方式来加速启动
$local:__asyncScript = {
    . "$env:DOTFILES\shell\pwsh\PSHelper_InteractiveAsync.ps1"
}

if ($env:VSCODE_INJECTION -or $env:TERM_PROGRAM -eq 'WarpTerminal') {
    # VSCode shell integration 脚本会重写 PSConsoleHostReadLine
    # 其实其他任何重写了这个函数都会导致 ProfileAsync 执行在
    # 非 Global Scope 中。目前遇到这问题只有放弃异步加载
    # 而且改了 PSConsoleHostReadLine 会导致在 VSCode 以外的环境
    # 加载 shellIntegration.ps1 无限死循环打印 prompt
    #
    # Warp Terminal 会触发 System.InvalidOperationException: Stack empty.
    # 错误瞬间暴毙
    . $__asyncScript
}
else {
    # 如果遇到 cmdlet not found 的错误，并且调大 Delay 也没有用
    # 比如如果不加载 oh-my-posh, 会提示 Get-Location 找不到
    # 那就在 Async 之前 Import-Module / 调用 cmdlet 来触发模块加载
    # 似乎因为在异步流程中向 ExecutionContext 加载的模块无法读取到
    # https://github.com/fsackur/ProfileAsync
    Import-Module $env:DOTFILES\shell\pwsh\Modules\ProfileAsync.psm1
    Import-ProfileAsync -Delay 200 $__asyncScript
}
Remove-Variable -Name __asyncScript
