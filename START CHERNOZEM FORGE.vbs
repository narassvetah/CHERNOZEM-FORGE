Option Explicit

Dim fso, shell, projectFolder, launcherPath, exitCode, logPath, message
Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")

projectFolder = fso.GetParentFolderName(WScript.ScriptFullName)
launcherPath = fso.BuildPath(projectFolder, "run_windows_silent.bat")

If Not fso.FileExists(launcherPath) Then
    MsgBox "The silent launcher file is missing:" & vbCrLf & launcherPath, vbCritical, "CHERNOZEM FORGE"
    WScript.Quit 1
End If

shell.CurrentDirectory = projectFolder
' Window style 0 hides the intermediate Command Prompt completely.
' Wait for environment setup so that setup errors can be reported to the user.
exitCode = shell.Run(Chr(34) & launcherPath & Chr(34), 0, True)

If exitCode <> 0 Then
    logPath = shell.ExpandEnvironmentStrings("%LOCALAPPDATA%") & "\CHERNOZEM FORGE\logs\launcher.log"
    message = "CHERNOZEM FORGE could not be started." & vbCrLf & vbCrLf & _
              "Error code: " & exitCode & vbCrLf & _
              "Details are recorded here:" & vbCrLf & logPath & vbCrLf & vbCrLf & _
              "Check that Python 3.11 or newer is installed. On the first launch, an internet connection is needed to install application packages."
    MsgBox message, vbExclamation, "CHERNOZEM FORGE"
End If
