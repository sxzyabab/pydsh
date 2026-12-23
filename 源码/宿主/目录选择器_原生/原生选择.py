'原生后端的跨平台单目录选择框'
from __future__ import annotations
import re,sys
from dataclasses import dataclass
from ...工具.原生命令 import 运行原生命令,原生命令错误,命令未找到
from .异常 import 目录选择器原生错误

@dataclass
class 选择钩子:
    '测试时替换平台和命令运行器。不传则用当前进程和运行原生命令'
    平台:str|None=None
    运行:object=None

替换=re.sub
对话框标题='选择工作区目录'
苹果面板="""
ObjC.import('AppKit');
function run(argv) {
  var app = $.NSApplication.sharedApplication;
  app.setActivationPolicy($.NSApplicationActivationPolicyAccessory);
  var mainMenu = $.NSMenu.alloc.init;
  mainMenu.addItem($.NSMenuItem.alloc.init);
  var editMenu = $.NSMenu.alloc.initWithTitle('Edit');
  var editItem = $.NSMenuItem.alloc.init;
  editItem.submenu = editMenu;
  mainMenu.addItem(editItem);
  editMenu.addItemWithTitleActionKeyEquivalent('Undo', 'undo:', 'z');
  editMenu.addItemWithTitleActionKeyEquivalent('Redo', 'redo:', 'Z');
  editMenu.addItemWithTitleActionKeyEquivalent('Cut', 'cut:', 'x');
  editMenu.addItemWithTitleActionKeyEquivalent('Copy', 'copy:', 'c');
  editMenu.addItemWithTitleActionKeyEquivalent('Paste', 'paste:', 'v');
  editMenu.addItemWithTitleActionKeyEquivalent('Select All', 'selectAll:', 'a');
  app.mainMenu = mainMenu;
  app.activateIgnoringOtherApps(true);
  var panel = $.NSOpenPanel.openPanel;
  panel.canChooseFiles = false;
  panel.canChooseDirectories = true;
  panel.canCreateDirectories = true;
  panel.allowsMultipleSelection = false;
  panel.message = argv[0];
  if (panel.runModal !== $.NSModalResponseOK) return '';
  var urls = panel.URLs;
  if (urls.count < 1) return '';
  return ObjC.unwrap(urls.objectAtIndex(0).path);
}"""

窗口脚本=(
    "Add-Type -AssemblyName System.Windows.Forms\n"
    "$框=New-Object System.Windows.Forms.FolderBrowserDialog\n"
    "$框.Description='选择工作区目录'\n"
    "$框.ShowNewFolderButton=$true\n"
    "if ($框.ShowDialog() -eq 'OK') { [Console]::Out.WriteLine($框.SelectedPath) }\n"
)


def 输出路径(标准输出:str)->str|None:
    '去掉尾部换行。空输出是取消'
    路径=替换(r'[\r\n]+$','',标准输出)
    if 路径=='':
        return None
    return 路径


def 是取消(错误:object)->bool:
    '图形选择框用退出码 1 表示用户取消'
    return isinstance(错误,原生命令错误) and 错误.退出码==1 and not isinstance(错误,命令未找到)


def 是缺命令(错误:object)->bool:
    '可执行文件不在 PATH'
    return isinstance(错误,命令未找到)


def 选原生目录(信号:object,钩子:选择钩子|None=None)->str|None:
    '按平台打开选择框。返回选中路径；取消返回 None'
    if 钩子 is None or 钩子.平台 is None:
        平台=sys.platform
    else:
        平台=钩子.平台
    if 钩子 is None or 钩子.运行 is None:
        运行=运行原生命令
    else:
        运行=钩子.运行
    不中止=type('不中止',(),{'aborted':False})()#宿主命令接口仍要这个对象，这里不会置位
    #macOS 用系统 JXA 打开面板
    if 平台=='darwin':
        参数=['-l','JavaScript','-e',苹果面板,对话框标题]
        结果=运行('osascript',参数,不中止)
        return 输出路径(结果['stdout'])
    #Windows 用 STA 下的 FolderBrowserDialog
    if 平台=='win32':
        参数=['-NoProfile','-STA','-Command',窗口脚本]
        结果=运行('powershell.exe',参数,不中止)
        return 输出路径(结果['stdout'])
    #Linux 先 zenity，缺命令再 kdialog。退出码 1 是取消
    if 平台=='linux':
        try:
            参数=['--file-selection','--directory','--title='+对话框标题]
            结果=运行('zenity',参数,不中止)
            return 输出路径(结果['stdout'])
        except Exception as 错误:
            if 是取消(错误):
                return None
            if not 是缺命令(错误):
                raise
        try:
            参数=['--getexistingdirectory','.','--title',对话框标题]
            结果=运行('kdialog',参数,不中止)
            return 输出路径(结果['stdout'])
        except Exception as 错误:
            if 是取消(错误):
                return None
            if 是缺命令(错误):
                raise 目录选择器原生错误('没有可用的原生目录选择器，请安装 zenity 或 kdialog')
            raise
    raise 目录选择器原生错误(f'当前平台不支持原生目录选择：{平台}')
