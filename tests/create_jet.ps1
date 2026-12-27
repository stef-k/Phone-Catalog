# Test fixture only. Create an empty Jet 4 database using 32-bit Windows PowerShell.
param([Parameter(Mandatory)][string]$Path)
$ErrorActionPreference = 'Stop'
if ([Environment]::Is64BitProcess -or (Test-Path -LiteralPath $Path)) {
    throw 'Use an unused fixture path and a 32-bit host.'
}
$catalog = New-Object -ComObject ADOX.Catalog
$catalog.Create("Provider=Microsoft.Jet.OLEDB.4.0;Data Source=$Path;Jet OLEDB:Engine Type=5;")
$table = New-Object -ComObject ADOX.Table
$table.ParentCatalog = $catalog
$table.Name = 'katalogos'
foreach ($name in 'ID','antapokritis','arithmos','pliris_titlos','stratopedo','paratirisis') {
    $column = New-Object -ComObject ADOX.Column
    $column.ParentCatalog = $catalog
    $column.Name = $name
    $column.Attributes = 2  # adColNullable
    if ($name -eq 'ID') {
        $column.Type = 3  # adInteger
    } else {
        $column.Type = 203  # adLongVarWChar
        $column.Properties.Item('Jet OLEDB:Allow Zero Length').Value = $true
    }
    $table.Columns.Append($column)
}
$catalog.Tables.Append($table)
$catalog.ActiveConnection.Close()
