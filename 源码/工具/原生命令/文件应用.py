'从拥有该路径的桌面查询原生文件关联'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json,os,re
lazy from . import 原生命令工具
lazy from .文件应用_linux import 发行版文件应用程序
lazy from .文件应用_windows import 视窗文件应用工具
lazy from .路径打开 import 路径打开工具
lazy from .类型 import 原生文件应用程序工具

MAC应用程序脚本=(
"ObjC.import('AppKit');\n"
"function run(argv) {\n"
"  var workspace = $.NSWorkspace.sharedWorkspace;\n"
"  var file = $.NSURL.fileURLWithPath(argv[0]);\n"
"  var preferred = workspace.URLForApplicationToOpenURL(file);\n"
"  var preferredPath = preferred.isNil() ? null : ObjC.unwrap(preferred.path);\n"
"  var urls = workspace.URLsForApplicationsToOpenURL(file);\n"
"  var apps = [];\n"
"  for (var i = 0; i < urls.count; i++) {\n"
"    var url = urls.objectAtIndex(i);\n"
"    var path = ObjC.unwrap(url.path);\n"
"    var image = null;\n"
"    if (argv[1] === 'icons') {\n"
"      var icon = workspace.iconForFile(path);\n"
"      var thumbnail = $.NSImage.alloc.initWithSize($.NSMakeSize(32, 32));\n"
"      thumbnail.lockFocus;\n"
"      icon.drawInRectFromRectOperationFraction($.NSMakeRect(0, 0, 32, 32), $.NSZeroRect, $.NSCompositingOperationSourceOver, 1);\n"
"      thumbnail.unlockFocus;\n"
"      var bitmap = $.NSBitmapImageRep.imageRepWithData(thumbnail.TIFFRepresentation);\n"
"      var png = bitmap.representationUsingTypeProperties($.NSBitmapImageFileTypePNG, $({}));\n"
"      image = png.isNil() ? null : 'data:image/png;base64,' + ObjC.unwrap(png.base64EncodedStringWithOptions(0));\n"
"    }\n"
"    var bundle = $.NSBundle.bundleWithURL(url);\n"
"    var bundleId = bundle.isNil() || bundle.bundleIdentifier.isNil() ? null : ObjC.unwrap(bundle.bundleIdentifier);\n"
"    var version = bundle.isNil() ? null : bundle.objectForInfoDictionaryKey('CFBundleShortVersionString');\n"
"    apps.push({\n"
"      id: path,\n"
"      name: ObjC.unwrap($.NSFileManager.defaultManager.displayNameAtPath(path)),\n"
"      default: path === preferredPath,\n"
"      icon: image,\n"
"      bundle: bundleId,\n"
"      version: version === null || version.isNil() ? null : String(ObjC.unwrap(version))\n"
"    });\n"
"  }\n"
"  return JSON.stringify(apps);\n"
"}"
)

class 文件应用工具:
    '按桌面查询已注册文件处理程序，并解析拥有该文件的桌面'

    @staticmethod
    def 查询文件应用程序(路径:str,信号:object,内部:dict,展示:bool)->list:
        '查询处理程序元数据'
        目标=文件应用工具.桌面目标(路径,信号,内部)
        运行=内部['run'] if 'run' in 内部 else 原生命令工具.运行原生命令
        if 目标['platform']=='linux':
            return 发行版文件应用程序(路径,信号,运行,内部['env'] if 'env' in 内部 else os.environ)
        if 目标['platform']=='darwin':
            结果=运行('osascript',['-l','JavaScript','-e',MAC应用程序脚本,目标['path'],'icons' if 展示 else 'handlers'],信号)
            查询结果=json.loads(结果['stdout'])
            if not isinstance(查询结果,list):
                raise ValueError('Invalid native application list')
            应用程序表=[]
            for 条目 in 查询结果:
                if not isinstance(条目,dict):
                    raise ValueError('Invalid native application entry')
                包值=条目['bundle'] if 'bundle' in 条目 else None
                if 包值 is None:
                    包=None
                elif not isinstance(包值,str):
                    raise ValueError('Invalid native application entry')
                else:
                    包=None if len(包值)==0 else 包值
                版本值=条目['version'] if 'version' in 条目 else None
                if 版本值 is None:
                    版本=None
                elif not isinstance(版本值,str):
                    raise ValueError('Invalid native application entry')
                else:
                    版本=None if len(版本值)==0 else 版本值
                应用记录=dict(原生文件应用程序工具.解析原生文件应用程序([条目])[0])
                应用记录['bundle']=包
                应用记录['version']=版本
                应用程序表.append(应用记录)
            if not 展示:
                return 应用程序表
            顺序=[]
            分组={}
            for 应用 in 应用程序表:
                if 应用['bundle'] is None:
                    顺序.append(应用)
                    continue
                分组键=应用['bundle']+'\0'+应用['name']
                下标=分组.get(分组键)
                if 下标 is None:
                    分组[分组键]=len(顺序)
                    顺序.append(应用)
                    continue
                持有=顺序[下标]
                if 持有['default']:
                    continue
                左侧版本=应用['version']
                右侧版本=持有['version']
                if 左侧版本 is None or 右侧版本 is None:
                    版本差=0 if 左侧版本 is 右侧版本 else (-1 if 左侧版本 is None else 1)
                else:
                    左侧分段=左侧版本.split('.')
                    右侧分段=右侧版本.split('.')
                    长度=max(len(左侧分段),len(右侧分段))
                    下标版本=0
                    版本差=0
                    while 下标版本<长度:
                        左段=int(左侧分段[下标版本]) if 下标版本<len(左侧分段) and 左侧分段[下标版本].isdigit() else 0
                        右段=int(右侧分段[下标版本]) if 下标版本<len(右侧分段) and 右侧分段[下标版本].isdigit() else 0
                        版本差=左段-右段
                        if 版本差!=0:
                            break
                        下标版本+=1
                if 应用['default'] or 版本差>0:
                    顺序[下标]=应用
            return [{'id':应用项['id'],'name':应用项['name'],'default':应用项['default'],'icon':应用项['icon']} for 应用项 in 顺序]
        if 目标['platform']!='win32':
            return []
        标准输出=视窗文件应用工具.视窗文件应用程序(目标['path'],None,信号,运行)
        return 原生文件应用程序工具.解析原生文件应用程序(json.loads(标准输出))

    @staticmethod
    def 桌面目标(路径:str,信号:object,内部:dict)->dict:
        '解析拥有该文件的桌面，含从 WSL 到达的 Windows 应用'
        系统=内部['platform'] if 'platform' in 内部 else ('win32' if os.name=='nt' else __import__('platform').system().lower())
        if 系统=='windows':
            系统='win32'
        if 系统=='macos':
            系统='darwin'
        if 系统=='linux' and 路径打开工具.原生文件管理器(内部)=='explorer':
            路径译文=(内部['run'] if 'run' in 内部 else 原生命令工具.运行原生命令)('wslpath',['-w',路径],信号)
            视窗路径=re.sub(r'[\r\n]+$','',路径译文['stdout'])
            if 视窗路径=='':
                raise ValueError('wslpath returned no Windows path')
            return {'platform':'win32','path':视窗路径}
        return {'platform':系统,'path':路径}

def 原生文件应用程序(路径:str,信号:object,内部:dict|None=None)->list:
    '按操作系统偏好顺序列出已注册处理程序'
    return 文件应用工具.查询文件应用程序(路径,信号,内部 or {},True)

def 打开原生文件应用程序(路径:str,应用程序:str,信号:object,内部:dict|None=None):
    '在当前已注册处理程序中打开文件'
    if 内部 is None:
        内部={}
    目标=文件应用工具.桌面目标(路径,信号,内部)
    运行=内部['run'] if 'run' in 内部 else 原生命令工具.运行原生命令
    if 目标['platform']=='win32':
        视窗文件应用工具.视窗文件应用程序(目标['path'],应用程序,信号,运行)
        return
    应用表=文件应用工具.查询文件应用程序(路径,信号,内部,False)
    if not any(应用项['id']==应用程序 for 应用项 in 应用表):
        raise ValueError('Application is not registered for this file')
    if 目标['platform']=='linux':
        运行('gio',['launch',应用程序,路径],信号)
    else:
        运行('open',['-a',应用程序,路径],信号)

__all__=['原生文件应用程序','打开原生文件应用程序']
