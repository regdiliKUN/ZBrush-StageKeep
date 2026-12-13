$Steps = @'
__STEPS__
'@
# stagekeep_ (copied from novice_): drive ZBrush in the guest with real input, step list. Acts only while a ZBrush-process window is foreground.
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @"
using System; using System.Text; using System.Runtime.InteropServices;
public class GI { public delegate bool CB(IntPtr h, IntPtr l);
 [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
 [DllImport("user32.dll")] public static extern bool EnumWindows(CB cb, IntPtr l);
 [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
 [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
 [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
 [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
 [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
 [DllImport("user32.dll")] public static extern short VkKeyScan(char c);
 [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, IntPtr extra);
 [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, IntPtr extra);
 public static IntPtr ZB() { IntPtr r = IntPtr.Zero; EnumWindows((h, l) => { var c = new StringBuilder(64); GetClassName(h, c, 64); if (IsWindowVisible(h) && c.ToString() == "ZBrush") { r = h; return false; } return true; }, IntPtr.Zero); return r; } }
"@
[void][GI]::SetProcessDPIAware()
$zp = Get-Process zbrush -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $zp) { "ABORT no zbrush"; exit 2 }
function FgOk {
  $h = [GI]::GetForegroundWindow(); $pid2 = 0; [void][GI]::GetWindowThreadProcessId($h, [ref]$pid2)
  return ($pid2 -eq $zp.Id)
}
if (-not (FgOk)) {
  $zb = [GI]::ZB()
  [GI]::keybd_event(0x12, 0, 0, [IntPtr]::Zero); [GI]::keybd_event(0x12, 0, 2, [IntPtr]::Zero)
  [void][GI]::SetForegroundWindow($zb); [void][GI]::BringWindowToTop($zb); Start-Sleep -Milliseconds 400
}
if (-not (FgOk)) { "ABORT foreground is not ZBrush"; exit 3 }
$sb = New-Object System.Text.StringBuilder 256; [void][GI]::GetWindowText([GI]::GetForegroundWindow(), $sb, 256); "fg: " + $sb.ToString()
$VK = @{ space=0x20; enter=0x0D; esc=0x1B; tab=0x09; del=0x2E; back=0x08; ctrl=0x11; shift=0x10; alt=0x12; up=0x26; down=0x28; left=0x25; right=0x27; home=0x24; end=0x23; f1=0x70 }
function KD($v) { [GI]::keybd_event([byte]$v, 0, 0, [IntPtr]::Zero) }
function KU($v) { [GI]::keybd_event([byte]$v, 0, 2, [IntPtr]::Zero) }
function Mods($m, $down) { foreach ($x in ($m -split '\+')) { if ($x) { if ($down) { KD $VK[$x] } else { KU $VK[$x] } } } }
function VkOf($k) { if ($VK.ContainsKey($k)) { return $VK[$k] } ; return ([GI]::VkKeyScan([char]$k) -band 0xFF) }
function Snap($name) {
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
  [System.Drawing.Graphics]::FromImage($bmp).CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
  $bmp.Save("\\vmware-host\Shared Folders\ZBTest\stagekeep\shot_$name.png"); "shot $name"
}
function Btn($down, $right) { if ($right) { if ($down) { 0x0008 } else { 0x0010 } } else { if ($down) { 0x0002 } else { 0x0004 } } }
foreach ($line in ($Steps -split "`n")) {
  $line = $line.Trim(); if (-not $line -or $line.StartsWith('#')) { continue }
  if (-not (FgOk)) { "ABORT lost foreground before: $line"; exit 4 }
  $a = $line -split '\s+', 2; $c = $a[0]; $r = if ($a.Count -gt 1) { $a[1] } else { '' }
  $p = $r -split '\s+'
  switch ($c) {
    'move'   { [void][GI]::SetCursorPos([int]$p[0], [int]$p[1]); Start-Sleep -Milliseconds 300 }
    'click'  { Mods $p[2] $true; [void][GI]::SetCursorPos([int]$p[0], [int]$p[1]); Start-Sleep -Milliseconds 250; [GI]::mouse_event(2,0,0,0,[IntPtr]::Zero); Start-Sleep -Milliseconds 120; [GI]::mouse_event(4,0,0,0,[IntPtr]::Zero); Mods $p[2] $false; Start-Sleep -Milliseconds 500 }
    'rclick' { [void][GI]::SetCursorPos([int]$p[0], [int]$p[1]); Start-Sleep -Milliseconds 250; [GI]::mouse_event(8,0,0,0,[IntPtr]::Zero); Start-Sleep -Milliseconds 120; [GI]::mouse_event(16,0,0,0,[IntPtr]::Zero); Start-Sleep -Milliseconds 500 }
    'dclick' { [void][GI]::SetCursorPos([int]$p[0], [int]$p[1]); Start-Sleep -Milliseconds 250; for ($i=0;$i -lt 2;$i++) { [GI]::mouse_event(2,0,0,0,[IntPtr]::Zero); Start-Sleep -Milliseconds 60; [GI]::mouse_event(4,0,0,0,[IntPtr]::Zero); Start-Sleep -Milliseconds 80 }; Start-Sleep -Milliseconds 500 }
    { $_ -in 'drag','rdrag' } {
      $x1=[int]$p[0];$y1=[int]$p[1];$x2=[int]$p[2];$y2=[int]$p[3]; $rt = ($c -eq 'rdrag')
      [void][GI]::SetCursorPos($x1, $y1); Start-Sleep -Milliseconds 250
      if ($p[5] -eq 'late') { [GI]::mouse_event((Btn $true $rt),0,0,0,[IntPtr]::Zero); Start-Sleep -Milliseconds 150; Mods $p[4] $true }
      else { Mods $p[4] $true; Start-Sleep -Milliseconds 150; [GI]::mouse_event((Btn $true $rt),0,0,0,[IntPtr]::Zero) }
      Start-Sleep -Milliseconds 100
      for ($i = 1; $i -le 16; $i++) { [void][GI]::SetCursorPos($x1 + ($x2-$x1)*$i/16, $y1 + ($y2-$y1)*$i/16); Start-Sleep -Milliseconds 45 }
      Start-Sleep -Milliseconds 150; [GI]::mouse_event((Btn $false $rt),0,0,0,[IntPtr]::Zero); Mods $p[4] $false; Start-Sleep -Milliseconds 800 }
    'key'    { Mods $p[1] $true; Start-Sleep -Milliseconds 60; $v = VkOf $p[0]; KD $v; Start-Sleep -Milliseconds 120; KU $v; Start-Sleep -Milliseconds 60; Mods $p[1] $false; Start-Sleep -Milliseconds 500 }
    'type'   { foreach ($ch in $r.ToCharArray()) { $s = [GI]::VkKeyScan($ch); $v = $s -band 0xFF; $sh = ($s -band 0x100) -ne 0; if ($sh) { KD 0x10 }; KD $v; Start-Sleep -Milliseconds 40; KU $v; if ($sh) { KU 0x10 }; Start-Sleep -Milliseconds 40 }; Start-Sleep -Milliseconds 300 }
    'spacedown' { [void][GI]::SetCursorPos([int]$p[0]-3, [int]$p[1]-3); Start-Sleep -Milliseconds 300; [void][GI]::SetCursorPos([int]$p[0], [int]$p[1]); Start-Sleep -Milliseconds 300; [GI]::keybd_event(0x20, 0x39, 0, [IntPtr]::Zero); for ($i=0;$i -lt 8;$i++) { Start-Sleep -Milliseconds 120; [GI]::keybd_event(0x20, 0x39, 0, [IntPtr]::Zero) }; Start-Sleep -Milliseconds 600 }
    'spaceup' { [GI]::keybd_event(0x20, 0x39, 2, [IntPtr]::Zero); Start-Sleep -Milliseconds 600 }
    'wheel'  { [void][GI]::SetCursorPos([int]$p[0], [int]$p[1]); Start-Sleep -Milliseconds 250; $n=[int]$p[2]; [uint32]$d = if ($n -lt 0) { 4294967176 } else { 120 }; for ($i=0;$i -lt [Math]::Abs($n);$i++) { [GI]::mouse_event(0x0800,0,0,$d,[IntPtr]::Zero); Start-Sleep -Milliseconds 80 }; Start-Sleep -Milliseconds 500 }
    'kd'     { KD (VkOf $p[0]); Start-Sleep -Milliseconds 400 }
    'ku'     { KU (VkOf $p[0]); Start-Sleep -Milliseconds 300 }
    'path'   { $pts = $r -split '\s+' | ForEach-Object { [int]$_ }; [void][GI]::SetCursorPos($pts[0], $pts[1]); Start-Sleep -Milliseconds 250; [GI]::mouse_event(2,0,0,0,[IntPtr]::Zero); for ($k=2; $k -lt $pts.Count; $k+=2) { $x0=$pts[$k-2];$y0=$pts[$k-1];$x1=$pts[$k];$y1=$pts[$k+1]; for ($i=1;$i -le 6;$i++){ [void][GI]::SetCursorPos($x0+($x1-$x0)*$i/6, $y0+($y1-$y0)*$i/6); Start-Sleep -Milliseconds 25 } }; Start-Sleep -Milliseconds 150; [GI]::mouse_event(4,0,0,0,[IntPtr]::Zero); Start-Sleep -Milliseconds 800 }
    'wait'   { Start-Sleep -Milliseconds ([int]$p[0]) }
    'shot'   { Snap $p[0] }
    default  { "unknown step: $line" }
  }
  "ok: $line"
}
