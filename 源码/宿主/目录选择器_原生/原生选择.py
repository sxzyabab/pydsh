'原生后端的跨平台单目录选择框'
from __future__ import annotations
lazy import re
lazy from dataclasses import dataclass
lazy from ...工具.原生命令 import 原生命令错误,命令未找到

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


class 原生选择工具:
    '原生目录选择框的输出与失败判定'
    @staticmethod
    def 输出路径(标准输出:str)->str|None:
        '去掉尾部换行。空输出是取消'
        路径=替换(r'[\r\n]+$','',标准输出)
        if 路径=='':
            return None
        return 路径

    @staticmethod
    def 是取消(错误:object)->bool:
        '图形选择框用退出码 1 表示用户取消'
        return isinstance(错误,原生命令错误) and 错误.退出码==1 and not isinstance(错误,命令未找到)

    @staticmethod
    def 是缺命令(错误:object)->bool:
        '可执行文件不在 PATH'
        return isinstance(错误,命令未找到)
