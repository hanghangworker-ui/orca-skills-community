# PowerShell wrapper for the same CLI and session as playwright_cli.sh
$ErrorActionPreference = 'Stop'
$cli = Get-Command npx.cmd -CommandType Application -ErrorAction Stop
$options = @('--yes', '--package', '@playwright/cli', 'playwright-cli')
if ($env:PLAYWRIGHT_CLI_SESSION -and -not ($args -match '^--session(=|$)')) {
    $options += @('--session', $env:PLAYWRIGHT_CLI_SESSION)
}
& $cli.Source @options @args
exit $LASTEXITCODE
