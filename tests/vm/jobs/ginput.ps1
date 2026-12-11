param([string]$Act = 'key', [string]$Key = '9', [int]$X = 0, [int]$Y = 0)
# Input inside the guest without VNC: bring ZBrush to the front, make sure the foreground window
# (for keys) or the window under the point (for clicks) really is ZBrush, otherwise do nothing.
Add-Type @"
using System; using System.Text; using System.Collections.Generic; using System.Runtime.InteropServices;
public class GI { public delegate bool CB(IntPtr h, IntPtr l);
 [StructLayout(LayoutKind.Sequential)] public struct P { public int X, Y; }
 [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
 [DllImport("user32.dll")] public static extern bool EnumWindows(CB cb, IntPtr l);
 [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
 [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
 [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
 [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
 [DllImport("user32.dll")] public static extern bool BringWindowToTop(IntPtr h);
 [DllImport("user32.dll")] public static extern IntPtr WindowFromPoint(P p);
 [DllImport("user32.dll")] public static extern IntPtr GetAncestor(IntPtr h, uint f);
 [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
 [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, IntPtr extra);
 [DllImport("user32.dll")] public static extern void mouse_event(uint f, int dx, int dy, uint d, IntPtr extra);
 public static IntPtr ZB() { IntPtr r = IntPtr.Zero; EnumWindows((h, l) => { var c = new StringBuilder(64); GetClassName(h, c, 64); if (IsWindowVisible(h) && c.ToString() == "ZBrush") { r = h; return false; } return true; }, IntPtr.Zero); return r; } }
"@
[void][GI]::SetProcessDPIAware()
$zb = [GI]::ZB()
if ($zb -eq [IntPtr]::Zero) { "ABORT no ZBrush window"; exit 2 }
[GI]::keybd_event(0x12, 0, 0, [IntPtr]::Zero); [GI]::keybd_event(0x12, 0, 2, [IntPtr]::Zero)
[void][GI]::SetForegroundWindow($zb); [void][GI]::BringWindowToTop($zb)
Start-Sleep -Milliseconds 400
$fg = [GI]::GetForegroundWindow()
if ($fg -ne $zb) { "ABORT foreground is " + $fg + " not ZBrush " + $zb; exit 3 }
if ($Act -eq 'click') {
  $p = New-Object GI+P; $p.X = $X; $p.Y = $Y
  $w = [GI]::GetAncestor([GI]::WindowFromPoint($p), 2)
  if ($w -ne $zb) { "ABORT window under " + $X + "," + $Y + " is " + $w + " not ZBrush"; exit 4 }
  [void][GI]::SetCursorPos($X, $Y); Start-Sleep -Milliseconds 300
  [GI]::mouse_event(0x0002, 0, 0, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds 200
  [GI]::mouse_event(0x0004, 0, 0, 0, [IntPtr]::Zero)
  "clicked " + $X + "," + $Y
} else {
  [void][GI]::SetCursorPos(2400, 1300); Start-Sleep -Milliseconds 300
  $vk = [byte][char]$Key
  [GI]::keybd_event(0x11, 0, 0, [IntPtr]::Zero); [GI]::keybd_event(0x10, 0, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds 80
  [GI]::keybd_event($vk, 0, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds 250
  [GI]::keybd_event($vk, 0, 2, [IntPtr]::Zero); Start-Sleep -Milliseconds 80
  [GI]::keybd_event(0x10, 0, 2, [IntPtr]::Zero); [GI]::keybd_event(0x11, 0, 2, [IntPtr]::Zero)
  "sent ctrl+shift+" + $Key
}
