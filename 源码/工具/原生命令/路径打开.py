from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import os,platform,re
lazy from pathlib import Path,PureWindowsPath
lazy from . import 原生命令工具
lazy from .异常 import 原生命令错误,原生命令结果非法,原生命令不支持

__all__=['路径打开工具']

浏览器文档={'.html','.htm','.xhtml','.svg'}

class 路径打开工具:
    '原生路径打开、揭示与文件管理器识别'

    @staticmethod
    def 有值(环境值:object)->bool:
        '某环境标记是否设为非空值'
        return 环境值 is not None and 环境值!=''

    @staticmethod
    def 是否视窗子系统(内部:dict|None=None)->bool:
        '用进程与内核标记区分 WSL 与桌面 Linux'
        if 内部 is None:
            内部={}
        环境=内部['env'] if 'env' in 内部 else os.environ
        if 路径打开工具.有值(环境.get('WSL_DISTRO_NAME')) or 路径打开工具.有值(环境.get('WSL_INTEROP')):
            return True
        发行=内部['osRelease'] if 'osRelease' in 内部 else platform.release()
        return 'microsoft' in 发行.lower()

    @staticmethod
    def 资源管理器目标(视窗路径:str)->str:
        '编码 Explorer 能原样接收的目标'
        文件网址=PureWindowsPath(视窗路径).as_uri()
        def 解码非ascii(匹配:object)->str:
            '把一段非 ASCII 百分号转义还原为字面字符'
            from urllib.parse import unquote as 解码百分号
            return 解码百分号(匹配.group(0))
        文件网址=re.sub(r'(?:%[89A-Fa-f][0-9A-Fa-f])+',解码非ascii,文件网址)
        return 文件网址.replace(',','%2C').replace('=','%3D')

    @staticmethod
    def 运行资源管理器(参数列表:list,信号:object,运行:可调用):
        '把目标交给 Explorer；退出码 1 视为委托交接'
        try:
            运行('explorer.exe',参数列表,信号)
        except 原生命令错误 as 错误:
            if 错误.退出码!=1:
                raise 错误

    @staticmethod
    def 打开视窗路径(路径:str,信号:object,运行:可调用):
        '经 Explorer 打开一条 Windows 可解析路径'
        路径打开工具.运行资源管理器([路径打开工具.资源管理器目标(路径)],信号,运行)

    @staticmethod
    def 按意图打开原生路径(路径:str,信号:object,意图:str,内部:dict|None=None):
        '为请求的打开意图派发一次无 shell 平台命令'
        if 内部 is None:
            内部={}
        系统=内部['platform'] if 'platform' in 内部 else ('win32' if os.name=='nt' else platform.system().lower())
        if 系统=='windows':
            系统='win32'#Node 平台名
        if 系统=='macos':
            系统='darwin'#Node 平台名
        运行=内部['run'] if 'run' in 内部 else 原生命令工具.运行原生命令
        环境=内部['env'] if 'env' in 内部 else os.environ
        是视窗子系统=系统=='linux' and 路径打开工具.是否视窗子系统(内部)
        扩展=Path(路径).suffix.lower()
        if not 是视窗子系统 and 意图=='default' and 扩展 in 浏览器文档:
            用浏览器成功=False
            if 系统=='darwin':
                try:
                    结果=运行('defaults',['read','com.apple.LaunchServices/com.apple.launchservices.secure'],信号)
                    去掉版本声明=re.sub(r'LSHandlerPreferredVersions\s*=\s*\{[^}]*\};','',结果['stdout'])
                    块匹配=re.search(r'\{[^{}]*LSHandlerURLScheme\s*=\s*"?https"?;[^{}]*\}',去掉版本声明)
                    if 块匹配 is None:
                        应用包标识=None
                    else:
                        包匹配=re.search(r'LSHandlerRoleAll\s*=\s*"?([\w.-]+)"?;',块匹配.group(0))
                        应用包标识=None if 包匹配 is None else 包匹配.group(1)
                except 原生命令错误:
                    应用包标识=None
                    用浏览器成功=False
                else:
                    if 应用包标识 is None:
                        用浏览器成功=False
                    else:
                        运行('open',['-b',应用包标识,路径],信号)
                        用浏览器成功=True
            elif 系统=='linux':
                浏览器=环境.get('BROWSER')
                if not 路径打开工具.有值(浏览器):
                    用浏览器成功=False
                else:
                    运行(浏览器,[路径],信号)
                    用浏览器成功=True
            if 用浏览器成功:
                return
        if 系统=='darwin':
            运行('open',['-t',路径] if 意图=='text-editor' else [路径],信号)
            return
        if 系统=='win32':
            路径打开工具.打开视窗路径(路径,信号,运行)
            return
        if 系统=='linux':
            if 是视窗子系统:
                路径译文=运行('wslpath',['-w',路径],信号)
                视窗路径=re.sub(r'[\r\n]+$','',路径译文['stdout'])
                if 视窗路径=='':
                    raise 原生命令结果非法('wslpath 没有返回 Windows 路径')
                路径打开工具.打开视窗路径(视窗路径,信号,运行)
                return
            运行('xdg-open',[路径],信号)
            return
        raise 原生命令不支持('本系统不支持原生路径打开器')

    @staticmethod
    def 可打开原生路径(内部:dict|None=None)->bool:
        '本宿主上路径交给原生打开器是否大致能到达桌面'
        if 内部 is None:
            内部={}
        系统=内部['platform'] if 'platform' in 内部 else ('win32' if os.name=='nt' else platform.system().lower())
        if 系统 in ('windows','win32','darwin','macos'):
            return True
        if 系统!='linux':
            return False
        环境=内部['env'] if 'env' in 内部 else os.environ
        return 路径打开工具.是否视窗子系统(内部) or 路径打开工具.有值(环境.get('DISPLAY')) or 路径打开工具.有值(环境.get('WAYLAND_DISPLAY'))

    @staticmethod
    def 原生文件管理器(内部:dict|None=None)->str|None:
        '识别原生文件管理器动作；不支持平台为 None'
        if 内部 is None:
            内部={}
        系统=内部['platform'] if 'platform' in 内部 else ('win32' if os.name=='nt' else platform.system().lower())
        if 系统 in ('darwin','macos'):
            return 'finder'
        if 系统 in ('win32','windows') or (系统=='linux' and 路径打开工具.是否视窗子系统(内部)):
            return 'explorer'
        return 'directory' if 系统=='linux' else None

    @staticmethod
    def 揭示原生路径(路径:str,信号:object,内部:dict|None=None):
        '在 Finder 或 Explorer 中揭示文件，或在 Linux 默认文件管理器中打开其父目录'
        if 内部 is None:
            内部={}
        系统=内部['platform'] if 'platform' in 内部 else ('win32' if os.name=='nt' else platform.system().lower())
        if 系统=='windows':
            系统='win32'#Node 平台名
        if 系统=='macos':
            系统='darwin'#Node 平台名
        运行=内部['run'] if 'run' in 内部 else 原生命令工具.运行原生命令
        管理器=路径打开工具.原生文件管理器({**内部,'platform':系统})
        if 管理器=='finder':
            运行('open',['-R',路径],信号)
            return
        if 管理器=='explorer':
            视窗路径=路径
            if 系统=='linux':
                路径译文=运行('wslpath',['-w',路径],信号)
                视窗路径=re.sub(r'[\r\n]+$','',路径译文['stdout'])
                if 视窗路径=='':
                    raise 原生命令结果非法('wslpath 没有返回 Windows 路径')
            路径打开工具.运行资源管理器(['/select,',路径打开工具.资源管理器目标(视窗路径)],信号,运行)
            return
        if 管理器=='directory':
            运行('xdg-open',[str(Path(路径).parent)],信号)
            return
        raise 原生命令不支持('本系统不支持原生文件管理器')

    @staticmethod
    def 打开原生路径(路径:str,信号:object,内部:dict|None=None):
        '用操作系统默认应用打开文件系统路径'
        路径打开工具.按意图打开原生路径(路径,信号,'default',内部)

    @staticmethod
    def 打开原生关联路径(路径:str,信号:object,内部:dict|None=None):
        '按文件类型关联打开路径，含 HTML 与 SVG'
        路径打开工具.按意图打开原生路径(路径,信号,'association',内部)

    @staticmethod
    def 打开原生文本文件(路径:str,信号:object,内部:dict|None=None):
        '打开文本文档以供编辑'
        路径打开工具.按意图打开原生路径(路径,信号,'text-editor',内部)
