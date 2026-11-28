Const DIR = "C:\noVNC"

Set wmi = GetObject("winmgmts:\\.\root\cimv2")

Sub KillTree(pid)
    For Each c In wmi.ExecQuery("SELECT * FROM Win32_Process WHERE ParentProcessId=" & pid)
        KillTree c.ProcessId
    Next
    For Each p In wmi.ExecQuery("SELECT * FROM Win32_Process WHERE ProcessId=" & pid)
        On Error Resume Next
        p.Terminate
        On Error GoTo 0
    Next
End Sub

' Kill any previous instance (old websockify.exe launcher or start_novnc.py) and its per-connection children
For Each p In wmi.ExecQuery("SELECT * FROM Win32_Process WHERE Name='websockify.exe' " & _
        "OR (Name='python.exe' AND (CommandLine LIKE '%start_novnc.py%' OR CommandLine LIKE '%websockify%'))")
    KillTree p.ProcessId
Next

Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = DIR
sh.Run """" & DIR & "\venv\Scripts\python.exe"" start_novnc.py --web=. " & _
       "--cert=lib\.novnc-certs\server.crt --key=lib\.novnc-certs\server.key " & _
       "--ssl-only --heartbeat=30 0.0.0.0:8090 localhost:5900", 0, False
