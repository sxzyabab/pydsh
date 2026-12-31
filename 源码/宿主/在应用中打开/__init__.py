'在应用中打开：本树直接列出已解析应用、取图标并启动。页面由 pywebbridge 画'
from __future__ import annotations
lazy import json,os,shutil
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...依赖.cordis import 服务
lazy from ...工具.启动环境 import 启动环境工具
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...工具.原生命令 import 桌面条目工具
lazy from ...存储.临时目录 import 临时目录工具
lazy from . import (
    异常,
    共享,#浏览器包仍按这些路径常量导入
    内部缝,
    目录,
    解析器,
)
lazy from .内部缝 import 内部#生产默认是空表
lazy from .目录 import 在应用中打开目录#菜单顺序的白名单
lazy from .共享 import 图标前缀,应用列表路由,打开路由
lazy from .解析器 import 解析工具,注册表视图一次
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '在应用中打开插件','在应用中打开服务','在应用中打开配置',
    '应用标识列表','图标载荷','打开结局',
    '异常','共享','内部缝','目录','解析器',
    '图标前缀','应用列表路由','打开路由',
]


@数据类(frozen=True)
class 应用标识列表:
    '已经解析到的应用标识，菜单顺序'
    应用:tuple

    def 转字典(自身)->dict:
        '写成线路字典'
        return {'apps':list(自身.应用)}


@数据类(frozen=True)
class 图标载荷:
    '一条应用的图标字节。没有图标时错误码有值'
    字节:object=None
    内容类型:str|None=None
    错误码:str|None=None
    消息:str|None=None

    def 转字典(自身)->dict:
        '写成线路字典'
        if 自身.错误码 is not None:
            return {'code':自身.错误码,'message':自身.消息}
        return {'bytes':自身.字节,'contentType':自身.内容类型}


@数据类(frozen=True)
class 打开结局:
    '一次打开请求的结果'
    成功:bool
    错误码:str|None=None
    消息:str|None=None

    def 转字典(自身)->dict:
        '写成线路字典'
        if 自身.成功 is True:
            return {'ok':True}
        return {'ok':False,'code':自身.错误码,'message':自身.消息}

class 在应用中打开配置(BaseModel):
    '三个期限都必填。未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    探测超时毫秒:int=Field(alias='probeTimeoutMs',ge=1,le=600_000,description='目录解析的宿主命令期限')
    图标超时毫秒:int=Field(alias='iconTimeoutMs',ge=1,le=600_000,description='图标提取的宿主命令期限')
    启动观察毫秒:int=Field(alias='launchWatchMs',ge=1,le=600_000,description='启动早失败的看护窗口')


class 在应用中打开服务(服务):
    '本树直接完成应用列表、图标和启动'
    def __init__(自身,上下文:上下文,配置值:在应用中打开配置):
        '以 openInApp 登记。解析表和图标缓存在这一生里只建一次'
        super().__init__(上下文,'openInApp')
        自身.配置值=配置值#三个期限
        自身.ssh=启动环境工具.经ssh拉起(启动环境工具.取启动环境(上下文))#只看进程层的 SSH 标记
        自身.解析映射=None#这一生只解析一次
        自身.图标缓存={}#标识 → 图标或 None。None 表示已经判定没有

    def 目录内部(自身)->dict:
        '测试钩子盖在 SSH 事实和 PATH 解析上面。后写的键生效'
        def 解析可执行(名:str)->object:
            '解析不到与不可用是同一件事'
            try:
                return 自身.ctx.subprocess.解析可执行文件(名)#命中的路径
            except Exception as 错误:#提供方拒绝表示这个名字不可用
                return None
        缝={'ssh':自身.ssh,'resolveExecutable':解析可执行}#插件补上的事实
        缝.update(内部['catalog'])#测试可以盖掉
        return 缝

    def 可用性(自身)->dict:
        '第一次需要目录时解析整表。SSH 拉起不探测，交回空表'
        if 自身.解析映射 is None:#还没解析
            事实=解析工具.补全内部事实(自身.目录内部())#补齐这一次
            if 事实.远程拉起:#远程拉起没有本地界面程序
                自身.解析映射={}
            else:
                注册表=注册表视图一次(自身.配置值.探测超时毫秒,事实)#整表共用一次注册表
                映射={}#标识 → 已验证启动。按目录顺序写入
                for 应用条目 in 在应用中打开目录:#菜单顺序，逐条同步解析
                    结果=解析工具.经注册表解析(应用条目,自身.配置值.探测超时毫秒,注册表,事实)
                    if 结果 is not None:#本机确实有
                        映射[应用条目.标识]=结果
                自身.解析映射=映射#之后的点击和刷新都用这张表
        return 自身.解析映射

    def 列出应用(自身)->应用标识列表:
        '返回已经解析到的应用标识'
        return 应用标识列表(tuple(自身.可用性().keys()))#菜单顺序的键

    def 图标(自身,标识:str)->图标载荷:
        '提供一条应用的图标字节。没有则返回 not-found'
        def 无图标()->图标载荷:
            '这条标识没有可提供的图标'
            return 图标载荷(错误码='not-found',消息='no icon for '+标识)

        应用条目=None
        for 条目 in 在应用中打开目录:
            if 条目.标识==标识:
                应用条目=条目
                break
        if 应用条目 is None:
            return 无图标()
        可用性记录=自身.可用性().get(应用条目.标识)
        if 可用性记录 is None:
            return 无图标()
        if 应用条目.标识 not in 自身.图标缓存:
            完成=解析工具.补全内部事实(自身.目录内部())
            结果=None
            if 完成.平台=='linux':#图标来自 desktop 的 Icon=
                规格=解析工具.平台规格于(应用条目,完成.平台)
                桌面标识=None if 规格 is None else 规格.桌面标识
                if 桌面标识 is not None:
                    条目文本=解析工具.查找桌面条目(桌面标识,完成)
                    图标名=None if 条目文本 is None else 条目文本.图标
                    if 图标名 is not None and 图标名!='':
                        结果=桌面条目工具.桌面应用程序图标(图标名,解析工具.xdg数据目录(完成))
            elif 可用性记录.图标 is None:
                结果=None
            #macOS：声明的 icns 用 sips -Z 128 转成 PNG，没有声明就扫 Resources
            elif 可用性记录.图标.种类=='app-bundle':
                包路径=可用性记录.图标.路径
                资源目录=os.path.join(包路径,'Contents','Resources')
                图标文件=None
                plist文本=解析工具.读取命令输出(
                    'plutil',
                    ['-convert','json','-o','-',os.path.join(包路径,'Contents','Info.plist')],
                    自身.配置值.图标超时毫秒,
                    完成,
                )
                if plist文本 is not None:
                    try:
                        声明=json.loads(plist文本)
                        值=声明.get('CFBundleIconFile') if isinstance(声明,dict) else None
                        if isinstance(值,str) and 值!='':
                            图标文件=值 if 值.endswith('.icns') else 值+'.icns'
                    except json.JSONDecodeError as 错误:#JSON 坏了，仍可扫 Resources
                        图标文件=None
                if 图标文件 is None:#声明没有，取 Resources 里第一个 icns
                    try:
                        for 文件名 in os.listdir(资源目录):
                            if 文件名.endswith('.icns'):
                                图标文件=文件名
                                break
                    except OSError as 错误:#没有 Resources
                        图标文件=None
                if 图标文件 is not None:
                    icns路径=os.path.join(资源目录,图标文件)
                    try:
                        os.stat(icns路径)#声明的文件要在磁盘上
                        有文件=True
                    except OSError as 错误:#plist 写了不存在的图标
                        有文件=False
                    if 有文件:
                        工作目录=临时目录工具.开临时目录('open-in-app')
                        try:
                            输出png=os.path.join(工作目录,'icon.png')
                            跑过=解析工具.读取命令输出(
                                'sips',
                                ['-s','format','png','-Z','128',icns路径,'--out',输出png],
                                自身.配置值.图标超时毫秒,
                                完成,
                            )
                            if 跑过 is not None:
                                try:
                                    with open(输出png,'rb') as 图片文件:
                                        字节=图片文件.read()
                                    结果=图标载荷(字节,'image/png')
                                except OSError as 错误:#sips 退出 0 但没写出文件
                                    结果=None
                        finally:
                            shutil.rmtree(工作目录,ignore_errors=True)#成败都删，删除失败也不往外抛
            #Windows：抽出可执行文件的关联图标，存成 PNG
            else:
                可执行路径=可用性记录.图标.路径
                工作目录=临时目录工具.开临时目录('open-in-app')
                try:
                    脚本路径=os.path.join(工作目录,'extract-icon.ps1')
                    输出png=os.path.join(工作目录,'icon.png')
                    提取图标脚本='\n'.join([#路径走 -File 的位置参数，不进命令行解析
                        'param([string]$Source, [string]$Target)',
                        '$ErrorActionPreference = "Stop"',
                        'Add-Type -AssemblyName System.Drawing',
                        '$icon = [System.Drawing.Icon]::ExtractAssociatedIcon($Source)',
                        'if ($null -eq $icon) { exit 1 }',
                        '$bitmap = $icon.ToBitmap()',
                        '$bitmap.Save($Target, [System.Drawing.Imaging.ImageFormat]::Png)',
                        '',
                    ])
                    with open(脚本路径,'w',encoding='utf-8',newline='\n') as 脚本文件:
                        脚本文件.write(提取图标脚本)
                    跑过=解析工具.读取命令输出('powershell.exe',[
                        '-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass',
                        '-File',脚本路径,可执行路径,输出png,
                    ],自身.配置值.图标超时毫秒,完成)
                    if 跑过 is not None:
                        try:
                            with open(输出png,'rb') as 图片文件:
                                字节=图片文件.read()
                            结果=图标载荷(字节,'image/png')
                        except OSError as 错误:#脚本退出 0 但没写出文件
                            结果=None
                finally:
                    shutil.rmtree(工作目录,ignore_errors=True)
            自身.图标缓存[应用条目.标识]=结果#含没有图标，避免重复提取
        图标=自身.图标缓存[应用条目.标识]
        if 图标 is None:
            return 无图标()
        return 图标

    def 打开(自身,应用:object,路径:object)->打开结局:
        '校验应用和绝对目录后启动已验证的启动器。可执行文件不见了就重解析这一条并再试一次'
        #校验不通过就返回错误对象，不抛
        if not isinstance(应用,str) or not isinstance(路径,str):
            return 打开结局(False,'bad-request','请求正文必须是 JSON，且含字符串 "app" 和 "path"')
        应用条目=None
        for 条目 in 在应用中打开目录:
            if 条目.标识==应用:
                应用条目=条目
                break
        可用性记录=None if 应用条目 is None else 自身.可用性().get(应用条目.标识)
        if 应用条目 is None or 可用性记录 is None:
            return 打开结局(False,'bad-request','未知或不可用的应用：'+应用)
        if 路径=='' or not os.path.isabs(路径):
            return 打开结局(False,'bad-request','path 必须是绝对目录路径')
        try:
            是目录=os.path.isdir(路径)
        except OSError as 错误:#不存在或没有权限
            是目录=False
        if not 是目录:
            return 打开结局(False,'not-found','目录不存在')
        结局=解析工具.启动已解析(可用性记录,路径,自身.配置值.启动观察毫秒,自身.目录内部())
        #启动器文件已经不在时重解析这一条。远程拉起不会再有本地启动器
        if 结局=='missing':
            映射=自身.可用性()
            事实=解析工具.补全内部事实(自身.目录内部())
            if 事实.远程拉起:
                新=None
            else:
                新=解析工具.经注册表解析(
                    应用条目,
                    自身.配置值.探测超时毫秒,
                    注册表视图一次(自身.配置值.探测超时毫秒,事实),
                    事实,
                )
            自身.图标缓存.pop(应用条目.标识,None)#旧图标作废
            if 新 is None:
                映射.pop(应用条目.标识,None)#下次列表不再提供
                结局='failed'
            else:
                映射[应用条目.标识]=新
                结局=解析工具.启动已解析(新,路径,自身.配置值.启动观察毫秒,自身.目录内部())
        if 结局=='launched':
            return 打开结局(True)
        return 打开结局(False,'launch-failed','failed to launch '+应用条目.标识)

class 在应用中打开插件:
    '在本树登记 openInApp，列表、图标和启动都走这个服务'
    依赖=['subprocess']#PATH 解析用，不等浏览器树
    Config=在应用中打开配置

    def __init__(自身,上下文:上下文,配置值:在应用中打开配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        在应用中打开服务(上下文,自身.配置值)

default=在应用中打开插件
