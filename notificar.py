import subprocess


def _ps(script):
    try:
        subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", script],
                       capture_output=True, timeout=30)
        return True
    except Exception as e:
        print(f"    [notify] falhou: {e}")
        return False


def toast(titulo, mensagem, painel_path=None):
    titulo = titulo.replace('"', "'")
    mensagem = mensagem.replace('"', "'")
    launch = ""
    if painel_path:
        uri = "file:///" + painel_path.replace("\\", "/")
        launch = f' activationType="protocol" launch="{uri}"'
    xml = f'''
$ErrorActionPreference = 'SilentlyContinue'
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
$template = @"
<toast{launch}>
  <visual><binding template="ToastGeneric">
    <text>{titulo}</text>
    <text>{mensagem}</text>
  </binding></visual>
</toast>
"@
$xmlDoc = New-Object Windows.Data.Xml.Dom.XmlDocument
$xmlDoc.LoadXml($template)
$toast = New-Object Windows.UI.Notifications.ToastNotification $xmlDoc
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("Radar de Estagios").Show($toast)
'''
    if _ps(xml):
        return True
    balloon = f'''
Add-Type -AssemblyName System.Windows.Forms
$n = New-Object System.Windows.Forms.NotifyIcon
$n.Icon = [System.Drawing.SystemIcons]::Information
$n.Visible = $true
$n.ShowBalloonTip(8000, "{titulo}", "{mensagem}", 'Info')
Start-Sleep -Seconds 9
$n.Dispose()
'''
    return _ps(balloon)
