diskpart /s X:\Windows\System32\diskpart.cmd

md C:\Install

robocopy D:\Windows\ C:\Install\ /MIR /COPYALL

D:\Windows\setup.exe /unattend:C:\Install\Autounattend.xml