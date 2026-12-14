Option Explicit

Dim fso, shell, folder, stream, pythonFile, pythonw, launcher
Dim logFolder, logFile, quote, command, result, text
Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
folder = fso.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = folder
pythonFile = fso.BuildPath(folder, "pythonw.txt")
If Not fso.FileExists(pythonFile) Then
    MsgBox "Missing pythonw.txt: " & pythonFile, vbCritical, "GUI launcher"
    WScript.Quit 1
End If
Set stream = CreateObject("ADODB.Stream")
stream.Type = 2
stream.Charset = "utf-8"
stream.Open
stream.LoadFromFile pythonFile
text = stream.ReadText
stream.Close
pythonw = Trim(Replace(Split(text, vbLf)(0), vbCr, ""))
If Len(pythonw) = 0 Then
    MsgBox "pythonw.txt is empty.", vbCritical, "GUI launcher"
    WScript.Quit 1
End If
pythonw = shell.ExpandEnvironmentStrings(pythonw)
pythonw = fso.GetAbsolutePathName(pythonw)
If Not fso.FileExists(pythonw) Then
    MsgBox "pythonw.exe not found: " & pythonw, vbCritical, "GUI launcher"
    WScript.Quit 1
End If
If LCase(fso.GetFileName(pythonw)) <> "pythonw.exe" Then
    MsgBox "pythonw.txt must point to pythonw.exe.", vbCritical, "GUI launcher"
    WScript.Quit 1
End If
launcher = fso.BuildPath(folder, "launcher.py")
If Not fso.FileExists(launcher) Then
    MsgBox "Missing launcher.py: " & launcher, vbCritical, "GUI launcher"
    WScript.Quit 1
End If
logFolder = fso.BuildPath(folder, "logs")
If Not fso.FolderExists(logFolder) Then fso.CreateFolder logFolder
logFile = fso.BuildPath(logFolder, fso.GetTempName & ".log")
quote = Chr(34)
command = quote & pythonw & quote & " " & quote & launcher & quote & _
    " " & quote & logFile & quote
result = shell.Run(command, 1, True)
If result <> 0 Then
    MsgBox "Application failed (exit code " & result & ")." & vbCrLf & _
        "See log: " & logFile, vbCritical, "GUI launcher"
End If
WScript.Quit result
