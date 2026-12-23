'浏览器正文份额的形状与读取。外部状态只在这里读一次'
from __future__ import annotations
from collections.abc import Callable as 可调用
from dataclasses import dataclass as 数据类
from ..浏览器.帧 import 空浏览器帧
from ..浏览器.浏览器持久化 import 当前浏览器目标

__all__=['空帧','地址失败文','浏览器规格','读浏览器规格']


def 地址失败文(失败:str)->str:
    '地址栏下面的那一句'
    if 失败=='empty':
        return '请输入地址。'
    if 失败=='invalid':
        return '这个地址无效或过长。'
    if 失败=='protocol':
        return '只支持 HTTP 和 HTTPS 地址；本地文件请使用文档预览。'
    if 失败=='credentials':
        return '地址不能包含用户名或密码。'
    if 失败=='application-origin':
        return '不能在嵌入浏览器中打开 DSH 应用自身。'
    return 失败


空帧=空浏览器帧()


def 计算取保存(标识:str)->可调用:
    '把存储快照读成这一签已保存的导航'
    def 取保存(状态:object)->dict|None:
        if 状态 is None:
            return None
        if 'byTab' not in 状态:
            return None
        按签=状态['byTab']
        if 按签 is None:
            return None
        if 标识 not in 按签:
            return None
        return 按签[标识]
    return 取保存


def 读初址(签:dict)->object|None:
    '新签导航参数里的 url。没有则 None'
    if 'navigation' not in 签 or 签['navigation'] is None:
        return None
    导航=签['navigation']
    if 'params' not in 导航 or 导航['params'] is None:
        return None
    参数=导航['params']
    if 'url' not in 参数:
        return None
    return 参数['url']


def 读目标址(目标:dict|None)->str|None:
    '恢复目标里的网址。没有则 None'
    if 目标 is None:
        return None
    网址=目标.get('url')
    return None if 网址 is None else str(网址)


def 读错误文(错误:dict|None)->str|None:
    '加载失败的一句。带码与说明时一起写出来'
    if 错误 is None:
        return None
    码=错误.get('code')
    说明=错误.get('description')
    if 码 is not None and 说明 is not None:
        return '页面加载失败 ('+str(码)+'): '+str(说明)
    return '页面加载失败；请刷新重试或在系统浏览器中打开。'


################################ 份额 ################################

@数据类(frozen=True)
class 浏览器规格:
    '一节浏览器正文的只读形状。渲染只读这里'
    标签标识:str=''
    打开页签:object=None
    标签动作:object=None
    出现标识:object=None
    修订:int=0
    未知:bool=False
    可后退:bool=False
    可前进:bool=False
    加载中:bool=False
    有目标:bool=False
    沙箱开启:object=None
    错误文:str|None=None
    地址失败:str|None=None
    目标址:str|None=None
    外部址:str|None=None
    恢复题:str|None=None
    恢复址:str|None=None
    显示占位:bool=False
    占位文:str=''
    刷新提示:str='刷新'
    刷新无障碍:str|None=None
    保存目标:object=None
    初始址:object=None
    桥错误文:str|None=None
    页面能力:object=None
    窗口:object=None
    页面会话:object=None
    挂载:object=None
    地址加载:object=None
    后退动作:object=None
    前进动作:object=None
    刷新动作:object=None
    恢复动作:object=None
    设沙箱动作:object=None


def 读浏览器规格(属性:dict)->浏览器规格:
    '''外部份额只在这里读一次。
    属性不是 dict 时抛 TypeError。
    页签 服务的 tab 里 id 是必需键；actions 缺席时没有打开页签与绑定命令。
    mount、loadUrl、goBack、goForward、reload、restore、setSandbox 与页面能力必需。
    浏览器存储 的快照按标签 id 取出已保存导航，再取当前目标当初始恢复目标。
    浏览器状态 缺席或返回 None 时按空帧处理，恢复目标取初始目标。
    frame 缺席或 target 为 None 时目标取恢复目标。
    address 为 unknown 时地址栏标未知；canGoBack、canGoForward、loading
    只有 True 才算；sandboxEnabled 缺席时没有沙箱开关。
    error 里 code 与 description 都在时合成带码的句子，否则用通用句。
    addressFailure 经 地址失败文 换成给人看的句子。
    占位只在既无恢复目标、又无错误、且目标缺席或正在加载时显示。
    refreshShortcut 的 keys 接在「刷新」后面，aria 作为无障碍快捷键。
    window 与其余键忽略。
    '''
    #必需动作先核对，再从页签和已存导航取出恢复目标
    if type(属性) is not dict:
        raise TypeError('浏览器体份额必须是 dict')
    for 名 in (
        '页签','mount','loadUrl','goBack','goForward',
        'reload','restore','setSandbox','页面能力',
    ):
        if 名 not in 属性 or 属性[名] is None:
            raise ValueError('浏览器体缺少 '+名)
    签=属性['页签'].读()['tab']
    标识=str(签['id'])
    动作=签.get('actions')
    打开页签=None if 动作 is None else 动作.get('openTab')
    出现标识=签.get('出现标识')
    初始址=读初址(签)
    保存目标=None
    浏览器存储=属性.get('浏览器存储')
    if 浏览器存储 is not None:
        取保存=计算取保存(标识)
        已存=取保存(浏览器存储.读快照())
        保存目标=当前浏览器目标(已存)
    桥错误文=None
    读错=属性.get('bridgeError')
    if callable(读错):
        错=读错()
        if 错 != None:
            桥错误文=str(错)
    #帧状态、错误和地址失败在恢复目标之后收成给人看的字段
    读状态=属性.get('浏览器状态')
    状态=None if 读状态 is None else 读状态(标识)
    帧=空帧 if 状态 is None else (状态.get('frame') or 空帧)
    if 状态 is None:
        恢复目标=保存目标
    else:
        恢复目标=状态.get('restoreTarget') or 保存目标
    目标=帧.get('target') or 恢复目标
    未知=帧.get('address')=='unknown'
    可后退=帧.get('canGoBack') is True
    可前进=帧.get('canGoForward') is True
    加载中=帧.get('loading') is True
    错误=帧.get('error')
    错误文=读错误文(错误)
    失败=None if 状态 is None else 状态.get('addressFailure')
    地址失败=None if 失败 is None else 地址失败文(失败)
    目标址=读目标址(目标)
    外部址=None if 未知 or 目标 is None else 目标址
    恢复题=None
    恢复址=None
    if 恢复目标 is not None:
        恢复题=读目标题(恢复目标)
        恢复址=读目标址(恢复目标)
    沙箱开启=帧.get('sandboxEnabled')
    #占位和刷新提示最后算，再交回整份规格
    显示占位=(
        恢复目标 is None
        and 错误 is None
        and (目标 is None or 加载中)
    )
    占位文='输入 HTTP(S) 地址开始浏览' if 目标 is None else '正在打开…'
    刷新提示='刷新'
    刷新无障碍=None
    快捷=签.get('refreshShortcut')
    if 快捷 is not None:
        键列=快捷.get('keys')
        if 键列 is not None:
            刷新提示=刷新提示+' '+' '.join(str(键) for 键 in 键列)
        aria=快捷.get('aria')
        if aria is not None:
            刷新无障碍=str(aria)
    修订=0 if 状态 is None else int(状态.get('addressRevision') or 0)
    能力=属性['页面能力']
    return 浏览器规格(
        标签标识=标识,
        打开页签=打开页签,
        标签动作=动作,
        出现标识=出现标识,
        修订=修订,
        未知=未知,
        可后退=可后退,
        可前进=可前进,
        加载中=加载中,
        有目标=目标 is not None,
        沙箱开启=沙箱开启,
        错误文=错误文,
        地址失败=地址失败,
        目标址=目标址,
        外部址=外部址,
        恢复题=恢复题,
        恢复址=恢复址,
        显示占位=显示占位,
        占位文=占位文,
        刷新提示=刷新提示,
        刷新无障碍=刷新无障碍,
        保存目标=保存目标,
        初始址=初始址,
        桥错误文=桥错误文,
        页面能力=能力,
        窗口=属性['window'],
        页面会话=能力.会话,
        挂载=属性['mount'],
        地址加载=属性['loadUrl'],
        后退动作=属性['goBack'],
        前进动作=属性['goForward'],
        刷新动作=属性['reload'],
        恢复动作=属性['restore'],
        设沙箱动作=属性['setSandbox'],
    )


def 读目标题(目标:dict)->str:
    '恢复目标的标题。没有则空串'
    题=目标.get('title')
    return '' if 题 is None else str(题)
