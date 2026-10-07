param([string]$in)
# For each floating shape: name, page of the shape, page of its anchor paragraph,
# and page + vertical position (pt) of the last line of the paragraph before the anchor.
$w = New-Object -ComObject Word.Application; $w.Visible = $false; $w.DisplayAlerts = 0
$d = $w.Documents.Open($in, $false, $true, $false)
$d.Repaginate()
foreach ($s in $d.Shapes) {
  $a = $s.Anchor
  $p = $a.Paragraphs.Item(1)
  $prev = $p.Previous(1)
  $e = $d.Range($prev.Range.End - 1, $prev.Range.End - 1)
  $txt = $prev.Range.Text; if ($txt.Length -gt 40) { $txt = $txt.Substring(0, 40) }
  "{0}|shape_pg={1}|anchor_pg={2}|prev_pg={3}|prev_y={4:N0}|prev_x={5:N0}|{6}" -f $s.Name, $a.Information(3), $a.Information(3), $e.Information(3), $e.Information(6), $e.Information(5), $txt.Trim()
}
$d.Close($false); $w.Quit()
