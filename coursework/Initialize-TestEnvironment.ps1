$keyNames = @(
    'TENZU_COURSEWORK_DB_PASSWORD',
    'TENZU_COURSEWORK_DJANGO_KEY',
    'TENZU_COURSEWORK_SIGNING_KEY'
)

foreach ($name in $keyNames) {
    if (-not [Environment]::GetEnvironmentVariable($name, 'Process')) {
        $random = [Security.Cryptography.RandomNumberGenerator]::GetBytes(32)
        [Environment]::SetEnvironmentVariable($name, [Convert]::ToHexString($random), 'Process')
    }
}

if (-not $env:TENZU_COURSEWORK_BUCKET) {
    $env:TENZU_COURSEWORK_BUCKET = 'tenzu-coursework-' + [Guid]::NewGuid().ToString('N').Substring(0, 12)
}
