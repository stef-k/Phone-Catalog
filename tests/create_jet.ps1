# Test fixture only. Create an empty Jet 4 database using 32-bit Windows PowerShell.
param([Parameter(Mandatory)][string]$Path)
$ErrorActionPreference = 'Stop'
if ([Environment]::Is64BitProcess -or (Test-Path -LiteralPath $Path)) {
    throw 'Use an unused fixture path and a 32-bit host.'
}
$catalog = New-Object -ComObject ADOX.Catalog
$connection = $catalog.Create("Provider=Microsoft.Jet.OLEDB.4.0;Data Source=$Path;Jet OLEDB:Engine Type=5;")
try {
    # Let Jet create nullable fields. Duplicate and NULL IDs are deliberate test inputs.
    $ddl = @'
CREATE TABLE katalogos (
    ID LONG, antapokritis TEXT(255), arithmos TEXT(255),
    pliris_titlos TEXT(255), stratopedo TEXT(255), paratirisis TEXT(255)
)
'@
    $null = $connection.Execute($ddl)
    $catalog.Tables.Refresh()
    $columns = $catalog.Tables.Item('katalogos').Columns
    # Preserve empty strings separately from NULL on the actual Jet columns.
    foreach ($name in 'antapokritis','arithmos','pliris_titlos','stratopedo','paratirisis') {
        $columns.Item($name).Properties.Item('Jet OLEDB:Allow Zero Length').Value = $true
    }
} catch {
    throw "Jet fixture failed at line $($_.InvocationInfo.ScriptLineNumber) - $($_.Exception.Message)"
} finally {
    $connection.Close()
}
