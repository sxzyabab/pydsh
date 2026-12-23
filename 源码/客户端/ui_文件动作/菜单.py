'文件和图片的原始字节菜单。不依赖在应用中打开'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import mimetypes
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from pywebbridge.js import new as 新建
from ...工具.工作区路径 import 文件媒体网址
from ..ui_基础界面组件 import 描边图标工具,常规描边
from .异常 import 文件动作错误
from .文件 import 文件来源,浏览器文件动作
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '登记文件菜单','图标另存描边',
    '文件条目','图片条目','菜单动作','提示跟随',
    '读文件条目','读图片条目','读字节结果','读状态结果',
    '动作描述','跟随描述','工作区文件作用域',
]


################################ 外部输入 ################################

@数据类(frozen=True)
class 文件条目:
    '文件菜单捕获的目标。会话标识与路径都由 Host 给'
    会话标识:str
    路径:str


@数据类(frozen=True)
class 图片条目:
    '''图片菜单捕获的目标。
    网址是捕获时的原件地址，不是缩略图。
    路径与会话标识同时有值时，才经授权读取会话文件。
    名称与媒体类型可以缺席；缺席时按网址补。'''
    网址:str
    名称:str|None=None
    媒体类型:str|None=None
    路径:str|None=None
    会话标识:str|None=None


@数据类(frozen=True)
class 菜单动作:
    '''一条菜单项。
    图标是 contextMenu.icon 槽里登记的键。
    执行失败时菜单用失败提示再提示一次。
    前置分隔为真时在这一项之前画分隔线。'''
    标识:str
    标签:str
    图标:str
    失败提示:str
    执行:可调用
    禁用:bool=False
    前置分隔:bool=False


@数据类(frozen=True)
class 提示跟随:
    '一条提示上的文字动作。执行失败用失败提示再提示一次'
    标签:str
    失败提示:str
    执行:可调用


def 读文件条目(值:object)->文件条目:
    '''文件菜单目标只在这里读一次。
    值不是 dict 时抛 文件动作错误。
    sessionId 与 path 必须给出，缺了就是 KeyError；其余键忽略。'''
    if type(值) is not dict:
        raise 文件动作错误('文件菜单目标必须是 dict')
    return 文件条目(会话标识=值['sessionId'],路径=值['path'])


def 读图片条目(值:object)->图片条目:
    '''图片菜单目标只在这里读一次。
    值不是 dict 时抛 文件动作错误。
    url 必须给出，缺了就是 KeyError。
    name、mediaType、path、sessionId 缺席、undefined 或为 None 时没有；
    其余键忽略。'''
    if type(值) is not dict:
        raise 文件动作错误('图片菜单目标必须是 dict')
    名称=值.get('name')
    媒体类型=值.get('mediaType')
    路径=值.get('path')
    会话标识=值.get('sessionId')
    return 图片条目(
        网址=值['url'],名称=名称,媒体类型=媒体类型,
        路径=路径,会话标识=会话标识)


def 读字节结果(值:object)->object:
    '''workspaceFiles.readBytes 的结果只在这里读一次。
    值不是 dict 时抛 文件动作错误；data 缺失时抛 KeyError。'''
    if type(值) is not dict:
        raise 文件动作错误('文件字节结果必须是 dict')
    return 值['data']


def 读状态结果(值:object)->object|None:
    '''workspaceFiles.stat 的结果只在这里读一次。
    值不是 dict 时抛 文件动作错误。
    absolutePath 缺席、undefined 或为 None 时返回 None：定位不到文件，
    依赖源文件的操作要禁用。'''
    if type(值) is not dict:
        raise 文件动作错误('文件状态结果必须是 dict')
    return 值.get('absolutePath')


def 工作区文件作用域(上下文:上下文,会话标识:object)->dict:
    '''会话标识收成 workspaceFiles 要的作用域。
    在线会话读它的头，不在线再读持久化快照。
    头里有 cwd 就用它，否则用部署的工作区根。
    两处都没有这个会话时抛 文件动作错误。'''
    头=None
    存活=上下文.sessions.获取(会话标识)
    if 存活 != None:
        头=存活.header
    if 头 == None:
        快照=上下文.sessionPersistence.观察(会话标识)
        if 快照 == None:
            raise 文件动作错误('会话不存在，无法定位工作区文件')
        头=快照['header']
    if 头 == None:
        raise 文件动作错误('会话没有头，无法定位工作区文件')
    根=头.get('cwd')
    if 根 is None:
        根=上下文.sandboxPolicy.工作区根
    return {'sessionId':会话标识,'workspaceRoot':根}


################################ 出参 ################################

def 动作描述(动作:菜单动作)->dict:
    '把菜单动作收成 contextMenus 认识的那一份 dict'
    描述={
        'id':动作.标识,
        'label':动作.标签,
        'icon':{'key':动作.图标},
        'failureLabel':动作.失败提示,
        'run':动作.执行,
    }
    if 动作.禁用:
        描述['disabled']=True
    if 动作.前置分隔:
        描述['separatorBefore']=True
    return 描述


def 跟随描述(跟随:提示跟随)->dict:
    '提示上的文字动作收成 contextMenus 认识的那一份 dict'
    return {'label':跟随.标签,'failureLabel':跟随.失败提示,'run':跟随.执行}


################################ 小工具 ################################

def 末段(路径:str)->str:
    '路径最后一段，两种斜杠都认。空串没有末段'
    if 路径=='':
        return ''
    斜=路径.rfind('/')
    反=路径.rfind('\\')
    return 路径[max(斜,反)+1:]


def 媒体类型(路径:str|None)->str:
    '''按路径或网址猜 MIME。猜不到就是空串。
    网址先去掉查询串与片段：它们不是文件名的一部分。'''
    if 路径 is None:
        return ''
    纯=路径
    if '://' in 路径:
        纯=路径.split('?')[0].split('#')[0]
    return mimetypes.guess_type(纯)[0] or ''


def 图标另存描边(属性:object=None)->object:
    '另存为的磁盘轮廓'
    return 描边图标工具.描边图标(属性,'0 0 16 16',[
        'M3 2.5h7.2L13.5 5.8V13.5H3z',
        'M5 2.5V6.2H10',
        'M5 13.5V9.2H11V13.5',
    ],16,常规描边)


################################ 登记 ################################

def 登记文件菜单(上下文:上下文,动作:浏览器文件动作):
    '''登记文件菜单和图片菜单。
    两个 resolve 都只返回菜单动作字典；提示走 contextMenus.notify。
    读取失败、定位失败都收成禁用或菜单自己的失败提示，不回抛渲染线程。'''

    def 读字节(会话标识:object,路径:str,类型:str,说明:str)->可调用:
        '经授权读会话文件。失败用调用方给的说明'

        def 读取(信号:object)->object:
            '一次读取。Blob 的媒体类型用猜出来的那一份'
            try:
                值=上下文.workspaceFiles.读取字节(
                    工作区文件作用域(上下文,会话标识),路径,{},信号)
            except Exception:
                #授权读取失败只让这一条动作失败，菜单本身还得画出来
                raise RuntimeError(说明)
            窗口=动作.取页()
            return 新建(窗口.Blob,[读字节结果(值)],{'type':类型})

        return 读取

    def 复制(来源:文件来源):
        '复制成功后提示'
        动作.复制图片(来源)
        上下文.contextMenus.notify('已复制',True)

    def 保存(来源:文件来源,模式:str):
        '保存后按结果显示提示。取消不提示'
        结果=动作.保存(来源,模式)
        if 结果.状态=='cancelled':
            return
        if 结果.状态=='requested':
            提示='已开始下载'
        elif 模式=='download':
            提示='下载完成'
        else:
            提示='已保存'
        跟随=None
        if 结果.状态=='saved':
            页面根=动作.取页().document.documentElement
            平台=页面根.getAttribute('data-platform')

            def 显示():
                '在文件夹里显示这次保存的位置'
                上下文.sessionController.打开工作区路径(
                    {'path':结果.路径,'action':'reveal'},None)

            跟随=提示跟随(
                标签='在 Finder 显示' if 平台=='darwin' else '在文件夹显示',
                失败提示='无法显示文件位置，请重试',
                执行=显示)
        上下文.contextMenus.notify(
            提示,True,None if 跟随 is None else 跟随描述(跟随))

    def 绑定复制(来源:文件来源)->可调用:
        '菜单回调不带参数，只收来源'

        def 执行():
            '复制这一张图'
            复制(来源)

        return 执行

    def 绑定保存(来源:文件来源,模式:str)->可调用:
        '菜单回调不带参数，只收来源与模式'

        def 执行():
            '按模式保存这一份来源'
            保存(来源,模式)

        return 执行

    def 文件菜单()->object:
        '工作区文件：图片可复制，其余按能否另存为给出下载或另存为'

        def 解析(目标:object,信号:object)->list:
            '先看文件是否还在。定位不到时依赖源文件的操作都禁用'
            条目=读文件条目(目标)
            try:
                绝对=读状态结果(上下文.workspaceFiles.读取状态(
                    工作区文件作用域(上下文,条目.会话标识),条目.路径,信号))
            except Exception:
                #元数据失败只禁用操作，菜单本身仍然出现
                绝对=None
            可用=绝对 is not None
            类型=媒体类型(条目.路径)
            窗口=动作.取页()
            网址=文件媒体网址(
                窗口.document.baseURI,
                绝对 if 绝对 is not None else 条目.路径)
            来源=文件来源(
                网址=网址 if 网址 is not None else 条目.路径,
                名称=末段(条目.路径),
                媒体类型=类型,
                读取=读字节(
                    条目.会话标识,条目.路径,类型,'源文件不可用'))
            列=[]
            if 类型.startswith('image/'):
                列.append(菜单动作(
                    标识='copyImage',标签='复制图片',
                    图标='file-actions.copy',
                    失败提示='无法复制，请检查内容是否可用后重试',
                    执行=绑定复制(来源),禁用=not 可用,前置分隔=True))
            if 类型.startswith('image/') or not 动作.canSaveAs:
                列.append(菜单动作(
                    标识='download',标签='下载',
                    图标='file-actions.download',
                    失败提示='无法保存文件，请检查源文件和目标位置后重试',
                    执行=绑定保存(来源,'download'),禁用=not 可用))
            if 动作.canSaveAs:
                列.append(菜单动作(
                    标识='saveAs',标签='另存为…',
                    图标='file-actions.save',
                    失败提示='无法保存文件，请检查源文件和目标位置后重试',
                    执行=绑定保存(来源,'saveAs'),禁用=not 可用))
            描述=[]
            for 一项 in 列:
                描述.append(动作描述(一项))
            return 描述

        return 上下文.contextMenus.register({
            'id':'file-actions.file','target':'file','order':200,
            'resolve':解析,
        })

    上下文.副作用(文件菜单,'file actions: file menu')

    def 图片菜单()->object:
        '已经捕获的图片。复制、下载，桌面再加另存为'

        def 解析(目标:object,_信号:object)->list:
            '用捕获时的地址，不等手势结束后再找'
            条目=读图片条目(目标)
            名称=条目.名称
            路径=条目.路径
            if 名称 is None and 路径 is not None:
                名称=末段(路径)
            类型=条目.媒体类型
            if not 类型:
                类型=媒体类型(名称 if 名称 is not None else 条目.网址)
            读取=None
            if 路径 is not None and 条目.会话标识 is not None:
                读取=读字节(
                    条目.会话标识,路径,类型 or '','原图不可用')
            来源=文件来源(
                网址=条目.网址,名称=名称,
                媒体类型=类型 or '',读取=读取)
            列=[
                菜单动作(
                    标识='copy',标签='复制图片',
                    图标='file-actions.copy',
                    失败提示='无法复制，请检查内容是否可用后重试',
                    执行=绑定复制(来源)),
                菜单动作(
                    标识='download',标签='下载',
                    图标='file-actions.download',
                    失败提示='无法保存文件，请检查源文件和目标位置后重试',
                    执行=绑定保存(来源,'download')),
            ]
            if 动作.canSaveAs:
                列.append(菜单动作(
                    标识='saveAs',标签='另存为…',
                    图标='file-actions.save',
                    失败提示='无法保存文件，请检查源文件和目标位置后重试',
                    执行=绑定保存(来源,'saveAs')))
            描述=[]
            for 一项 in 列:
                描述.append(动作描述(一项))
            return 描述

        return 上下文.contextMenus.register({
            'id':'file-actions.image','target':'image','order':100,
            'resolve':解析,
        })

    上下文.副作用(图片菜单,'file actions: image menu')
