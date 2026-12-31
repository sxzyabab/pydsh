'''原生请求与结果的唯一声明。模型可见模式、准入校验、失败路径都从这里出。

线上方法名与字段名保持上游原文；类型由注解给出，约束由字段行给出。'''
from __future__ import annotations
lazy from base64 import b64decode as 解码base64,b64encode as 编码base64
lazy from typing import Literal
lazy from ...工具.值 import 解析数据类,字段,任意json,未出现,字段问题,字段要求工具
lazy from .类型 import 参数错误,协议错误

__all__=[
    '请求','请求模式','尝试请求','请求问题消息',
    '应用程序结果','运行应用程序结果','发现应用程序结果','窗口结果','状态结果',
    '原生截图结果','截图结果','能力结果','动作结果','悬停结果','显示结果','授权结果',
    '动作名结果','动作模式结果',
]

标识上限=2**32-1#窗口与像素标识的上界
进程上限=2**31-1
窗口标识格式='必须是 1 到 2^32-1 的规范十进制字符串'#上游 RequestAdmission 只收这一种写法
修饰键类型=Literal['command','control','ctrl','option','alt','shift','win','fn']
按钮类型=Literal['left','right','middle']
方向类型=Literal['down','up']
悬停路线类型=Literal['accessibility','system-pointer','window-message']
选择种类类型=Literal['text','cursor_before','cursor_after']
粘贴格式类型=Literal['text','html']
坐标空间类型=Literal['window-points','window-pixels']
图像类型类型=Literal['image/png','image/jpeg','image/webp','image/gif']


################################ 字段校验函数 ################################

def 是窗口标识(值:object)->object:
    '1 到 2^32-1 的规范十进制字符串，没有前导零'
    if not isinstance(值,str) or len(值)==0 or not 值.isdigit() or 值.isascii() is False:
        raise ValueError(窗口标识格式)
    if len(值)>1 and 值[0]=='0':
        raise ValueError(窗口标识格式)
    if int(值)>标识上限:
        raise ValueError(窗口标识格式)
    return 值


def 是规范base64(值:object)->object:
    '非空且再编码后与原文一致，同时拒绝空白、缺失填充与非零填充位'
    if not isinstance(值,str) or len(值)==0:
        raise ValueError('必须是非空字符串')
    try:
        原文=解码base64(值,validate=True)
    except Exception:
        raise ValueError('必须是规范的 base64 图像数据') from None
    if 编码base64(原文).decode('ascii')!=值:
        raise ValueError('必须是规范的 base64 图像数据')
    return 值


def 是摘要(值:object)->object:
    '64 位小写十六进制'
    if not isinstance(值,str) or len(值)!=64 or any(字 not in '0123456789abcdef' for 字 in 值):
        raise ValueError('必须是 64 位小写十六进制')
    return 值


def 是动作模式属性(值:object)->object:
    '只认 argument 这一个嵌套定义'
    if not isinstance(值,dict) or set(值)!={'argument'} or not isinstance(值['argument'],dict):
        raise ValueError('只能是 {argument: 对象}')
    return 值


def 是动作模式必填(值:object)->object:
    '空表或只有 argument 一项'
    if not isinstance(值,list):
        raise ValueError('必须是数组')
    if len(值)==0:
        return 值
    if len(值)==1 and 值[0]=='argument':
        return 值
    raise ValueError('只能是 [] 或 ["argument"]')


################################ 请求 ################################

@解析数据类(错误=参数错误)
class 空参数:
    '没有参数'
    pass


@解析数据类(错误=参数错误)
class 查询参数:
    '按名称、包标识或绝对路径搜索'
    query:str|None


@解析数据类(错误=参数错误)
class 选择参数:
    '应用程序选择器'
    selector:str=字段(最小长度=1)


@解析数据类(错误=参数错误)
class 应用目标:
    '只要应用程序句柄'
    appHandle:str=字段(最小长度=1)


@解析数据类(错误=参数错误)
class 窗口目标:
    '应用程序句柄与窗口'
    appHandle:str=字段(最小长度=1)
    windowId:str=字段(校验=是窗口标识)


@解析数据类(错误=参数错误)
class 显示参数:
    '恢复窗口，可显式指定'
    appHandle:str=字段(最小长度=1)
    windowId:str|未出现=字段(校验=是窗口标识)


@解析数据类(错误=参数错误)
class 观察参数:
    '读取辅助功能树，可限定遍历深度与是否展开菜单'
    appHandle:str=字段(最小长度=1)
    windowId:str|未出现=字段(校验=是窗口标识)
    includeMenus:bool|未出现=字段()
    details:bool|未出现=字段()
    showDiff:bool|未出现=字段()
    maxElements:int|未出现=字段(最小值=1,最大值=10000)
    maxDepth:int|未出现=字段(最小值=1,最大值=100)


@解析数据类(错误=参数错误)
class 快照目标:
    '元素目标：来自一次观察的快照与元素'
    appHandle:str=字段(最小长度=1)
    windowId:str|未出现=字段(校验=是窗口标识)
    snapshotId:str=字段(最小长度=1)
    elementId:str=字段(最小长度=1)


@解析数据类(错误=参数错误)
class 动作名参数:
    '动作名'
    action:str=字段(最小长度=1)


@解析数据类(错误=参数错误)
class 执行动作参数:
    '执行元素公布的动作，可带一个直接 JSON 参数'
    appHandle:str=字段(最小长度=1)
    windowId:str|未出现=字段(校验=是窗口标识)
    snapshotId:str=字段(最小长度=1)
    elementId:str=字段(最小长度=1)
    action:str=字段(最小长度=1)
    argument:任意json|未出现=字段()


@解析数据类(错误=参数错误)
class 赋值参数:
    '给元素写一个 JSON 值'
    appHandle:str=字段(最小长度=1)
    windowId:str|未出现=字段(校验=是窗口标识)
    snapshotId:str=字段(最小长度=1)
    elementId:str=字段(最小长度=1)
    value:任意json


@解析数据类(错误=参数错误)
class 选择文本参数:
    '选择唯一一段字面文本，或把光标放在它前面或后面'
    appHandle:str=字段(最小长度=1)
    windowId:str|未出现=字段(校验=是窗口标识)
    snapshotId:str=字段(最小长度=1)
    elementId:str=字段(最小长度=1)
    text:str=字段(最小长度=1)
    prefix:str|未出现=字段()
    suffix:str|未出现=字段()
    selectionType:选择种类类型|未出现=字段()


@解析数据类(错误=参数错误)
class 按下参数:
    '在当前指针位置按下或松开一个按钮'
    appHandle:str=字段(最小长度=1)
    windowId:str=字段(校验=是窗口标识)
    mouseButton:按钮类型
    direction:方向类型


@解析数据类(错误=参数错误)
class 文本输入参数:
    '在当前焦点输入文本'
    appHandle:str=字段(最小长度=1)
    windowId:str|未出现=字段(校验=是窗口标识)
    text:str


@解析数据类(错误=参数错误)
class 粘贴参数:
    '通过应用程序的标准粘贴命令写入'
    appHandle:str=字段(最小长度=1)
    windowId:str|未出现=字段(校验=是窗口标识)
    text:str
    format:粘贴格式类型|未出现=字段()


@解析数据类(错误=参数错误)
class 按键参数:
    '按下并松开一次完整按键'
    appHandle:str=字段(最小长度=1)
    windowId:str|未出现=字段(校验=是窗口标识)
    key:str=字段(最小长度=1)
    modifiers:tuple[修饰键类型,...]|未出现=字段()
    useSystemInput:bool|未出现=字段()


@解析数据类(错误=参数错误)
class 键事件参数:
    '只发一次按下或松开'
    appHandle:str=字段(最小长度=1)
    windowId:str|未出现=字段(校验=是窗口标识)
    key:str=字段(最小长度=1)
    direction:方向类型
    useSystemInput:bool|未出现=字段()


@解析数据类(错误=参数错误)
class 截图参数:
    '捕获选定窗口'
    appHandle:str=字段(最小长度=1)
    windowId:str=字段(校验=是窗口标识)


@解析数据类(错误=参数错误)
class 像素坐标目标:
    '绝对像素坐标。normalized 省略或为假'
    appHandle:str=字段(最小长度=1)
    windowId:str=字段(校验=是窗口标识)
    snapshotId:str|未出现=字段(最小长度=1)
    normalized:Literal[False]|未出现=字段()
    x:float=字段(最小值=0)
    y:float=字段(最小值=0)


@解析数据类(错误=参数错误)
class 千分坐标目标:
    '窗口宽高的整数千分比，0 到 999'
    appHandle:str=字段(最小长度=1)
    windowId:str=字段(校验=是窗口标识)
    snapshotId:str|未出现=字段(最小长度=1)
    normalized:Literal[True]
    x:int=字段(最小值=0,最大值=999)
    y:int=字段(最小值=0,最大值=999)


@解析数据类(错误=参数错误)
class 位移目标:
    '有符号 32 位点增量，不换算'
    appHandle:str=字段(最小长度=1)
    windowId:str=字段(校验=是窗口标识)
    x:int=字段(最小值=-2147483648,最大值=2147483647)
    y:int=字段(最小值=-2147483648,最大值=2147483647)
    moveBy:Literal[True]


@解析数据类(错误=参数错误)
class 元素点击目标:
    '元素目标加可选指针字段'
    appHandle:str=字段(最小长度=1)
    windowId:str|未出现=字段(校验=是窗口标识)
    snapshotId:str=字段(最小长度=1)
    elementId:str=字段(最小长度=1)
    mouseButton:按钮类型|未出现=字段()
    clickCount:Literal[1,2]|未出现=字段()
    holdMs:int|未出现=字段(最小值=0)
    modifiers:tuple[修饰键类型,...]|未出现=字段()


@解析数据类(错误=参数错误)
class 像素点击目标:
    '像素坐标加可选指针字段'
    appHandle:str=字段(最小长度=1)
    windowId:str=字段(校验=是窗口标识)
    snapshotId:str|未出现=字段(最小长度=1)
    normalized:Literal[False]|未出现=字段()
    x:float=字段(最小值=0)
    y:float=字段(最小值=0)
    mouseButton:按钮类型|未出现=字段()
    clickCount:Literal[1,2]|未出现=字段()
    holdMs:int|未出现=字段(最小值=0)
    modifiers:tuple[修饰键类型,...]|未出现=字段()


@解析数据类(错误=参数错误)
class 千分点击目标:
    '千分坐标加可选指针字段'
    appHandle:str=字段(最小长度=1)
    windowId:str=字段(校验=是窗口标识)
    snapshotId:str|未出现=字段(最小长度=1)
    normalized:Literal[True]
    x:int=字段(最小值=0,最大值=999)
    y:int=字段(最小值=0,最大值=999)
    mouseButton:按钮类型|未出现=字段()
    clickCount:Literal[1,2]|未出现=字段()
    holdMs:int|未出现=字段(最小值=0)
    modifiers:tuple[修饰键类型,...]|未出现=字段()


@解析数据类(错误=参数错误)
class 像素滚动目标:
    '像素坐标加两个轴向的行增量'
    appHandle:str=字段(最小长度=1)
    windowId:str=字段(校验=是窗口标识)
    snapshotId:str|未出现=字段(最小长度=1)
    normalized:Literal[False]|未出现=字段()
    x:float=字段(最小值=0)
    y:float=字段(最小值=0)
    deltaLinesX:int=字段(最小值=-10,最大值=10)
    deltaLinesY:int=字段(最小值=-10,最大值=10)


@解析数据类(错误=参数错误)
class 千分滚动目标:
    '千分坐标加两个轴向的行增量'
    appHandle:str=字段(最小长度=1)
    windowId:str=字段(校验=是窗口标识)
    snapshotId:str|未出现=字段(最小长度=1)
    normalized:Literal[True]
    x:int=字段(最小值=0,最大值=999)
    y:int=字段(最小值=0,最大值=999)
    deltaLinesX:int=字段(最小值=-10,最大值=10)
    deltaLinesY:int=字段(最小值=-10,最大值=10)


@解析数据类(错误=参数错误)
class 像素拖拽目标:
    '同一窗口内的像素拖拽端点'
    appHandle:str=字段(最小长度=1)
    windowId:str=字段(校验=是窗口标识)
    snapshotId:str|未出现=字段(最小长度=1)
    normalized:Literal[False]|未出现=字段()
    fromX:float=字段(最小值=0)
    fromY:float=字段(最小值=0)
    toX:float=字段(最小值=0)
    toY:float=字段(最小值=0)
    mouseButton:按钮类型|未出现=字段()
    modifiers:tuple[修饰键类型,...]|未出现=字段()


@解析数据类(错误=参数错误)
class 千分拖拽目标:
    '同一窗口内的千分比拖拽端点'
    appHandle:str=字段(最小长度=1)
    windowId:str=字段(校验=是窗口标识)
    snapshotId:str|未出现=字段(最小长度=1)
    normalized:Literal[True]
    fromX:int=字段(最小值=0,最大值=999)
    fromY:int=字段(最小值=0,最大值=999)
    toX:int=字段(最小值=0,最大值=999)
    toY:int=字段(最小值=0,最大值=999)
    mouseButton:按钮类型|未出现=字段()
    modifiers:tuple[修饰键类型,...]|未出现=字段()


方法表={
    'getCapabilities':(空参数,),
    'listApps':(空参数,),
    'findApps':(查询参数,),
    'getApp':(选择参数,),
    'launchApp':(应用目标,),
    'activate':(应用目标,),
    'show':(显示参数,),
    'listWindows':(应用目标,),
    'getState':(观察参数,),
    'listActions':(快照目标,),
    'getActionSchema':(动作名参数,),
    'performAction':(执行动作参数,),
    'invoke':(快照目标,),
    'toggleMouse':(按下参数,),
    'mouseMove':(快照目标,像素坐标目标,千分坐标目标,位移目标),
    'click':(元素点击目标,像素点击目标,千分点击目标),
    'setValue':(赋值参数,),
    'selectText':(选择文本参数,),
    'typeText':(文本输入参数,),
    'paste':(粘贴参数,),
    'pressKey':(按键参数,),
    'sendKeyEvent':(键事件参数,),
    'scroll':(像素滚动目标,千分滚动目标),
    'drag':(像素拖拽目标,千分拖拽目标),
    'screenshot':(截图参数,),
}


def 请求问题消息(问题列表:object)->str:
    '把收集到的问题收成一行给模型看的字段说明'
    片段=[]
    for 项 in 问题列表:
        路径='.'.join(['params']+[str(段) for 段 in 项.路径]) if len(项.路径)>0 else 'params'
        片段.append(路径+': '+项.消息)
    return '; '.join(片段)


def 尝试请求(输入值:object)->tuple:
    '校验模型操作。成功时返回收下的请求，失败时返回问题表'
    if not isinstance(输入值,dict):
        return False,None,(字段问题((),'期望 object，收到 '+type(输入值).__name__),)
    if 'method' not in 输入值:
        return False,None,(字段问题(('method',),'缺少方法名'),)
    方法=输入值['method']
    if not isinstance(方法,str) or 方法 not in 方法表:
        return False,None,(字段问题(('method',),f'判别值无效：{方法!r}'),)
    多余=[键 for 键 in 输入值 if 键 not in ('method','params')]
    if len(多余)>0:
        return False,None,(字段问题((),'不认识的顶层键 '+', '.join(多余)),)
    参数=输入值['params'] if 'params' in 输入值 else None
    if not isinstance(参数,dict):
        return False,None,(字段问题(('params',),'期望 object'),)
    问题=[]
    for 类 in 方法表[方法]:
        try:
            收下=类.解析(参数)
        except 参数错误 as 错误:
            问题.append(字段问题((),str(错误)))
            continue
        return True,{'method':方法,'params':收下.转字典()},()
    return False,None,tuple(问题)


def 请求(输入值:object)->dict:
    '校验并返回模型操作'
    成功,数据,问题列表=尝试请求(输入值)
    if not 成功:
        raise 参数错误(请求问题消息(问题列表) or '请求无效')
    return 数据


def 请求模式()->dict:
    '模型可见的请求模式：每个方法一支，方法内有多个参数形状时给 oneOf'
    分支=[]
    for 方法,变体 in 方法表.items():
        形状=[字段要求工具.解析数据类模式(类) for 类 in 变体]
        参数模式=形状[0] if len(形状)==1 else {'oneOf':形状}
        分支.append({
            'type':'object',
            'properties':{'method':{'type':'string','const':方法},'params':参数模式},
            'required':['method','params'],
            'additionalProperties':False,
        })
    return {'oneOf':分支}


################################ 结果 ################################

@解析数据类(错误=协议错误,容忍未知键=True)
class 边界:
    '全局点边界'
    x:float
    y:float
    width:float=字段(最小值=0)
    height:float=字段(最小值=0)


@解析数据类(错误=协议错误,容忍未知键=True)
class 正边界:
    '截图当时的窗口尺寸必须非零'
    x:float
    y:float
    width:float=字段(最小值=0,正数=True)
    height:float=字段(最小值=0,正数=True)


@解析数据类(错误=协议错误,容忍未知键=True)
class 窗口项:
    '一个窗口记录'
    windowId:str=字段(校验=是窗口标识)
    pid:int=字段(最小值=1,最大值=进程上限)
    appName:str
    title:str
    bounds:边界
    isOnScreen:bool
    onCurrentSpace:bool|None


@解析数据类(错误=协议错误,容忍未知键=True)
class 状态:
    '带窗口和进程身份的观察，用来拒绝过期目标'
    appHandle:str=字段(最小长度=1)
    pid:int=字段(最小值=1,最大值=进程上限)
    windowId:str|None=字段(校验=是窗口标识)
    focusedWindowId:str|None|未出现=字段(校验=是窗口标识)
    snapshotId:str=字段(最小长度=1)
    tree:str
    windows:tuple[窗口项,...]
    truncated:bool
    hasUnreadableElements:bool|未出现=字段()


@解析数据类(错误=协议错误,容忍未知键=True)
class 原生截图:
    '宿主准备图像之前的原始 PNG 和窗口点几何'
    mimeType:Literal['image/png']
    data:str=字段(校验=是规范base64)
    pixelWidth:int=字段(最小值=1,最大值=标识上限)
    pixelHeight:int=字段(最小值=1,最大值=标识上限)
    windowId:str=字段(校验=是窗口标识)
    bounds:正边界
    coordinateSpace:坐标空间类型


@解析数据类(错误=协议错误,容忍未知键=True)
class 截图:
    '编码后的模型请求图像'
    mimeType:图像类型类型
    data:str=字段(校验=是规范base64)
    pixelWidth:int=字段(最小值=1,最大值=标识上限)
    pixelHeight:int=字段(最小值=1,最大值=标识上限)
    windowId:str=字段(校验=是窗口标识)
    bounds:正边界
    coordinateSpace:Literal['screenshot-pixels']


@解析数据类(错误=协议错误,容忍未知键=True)
class 权限:
    '系统权限报告'
    accessibility:bool
    screenRecording:bool


@解析数据类(错误=协议错误,容忍未知键=True)
class 能力:
    '报告权限，不打开系统权限对话框'
    platform:str
    permissions:权限
    appLevelAccessibility:bool
    systemInput:bool=字段(默认值=False)
    keyboard:tuple[Literal['app','window'],...]
    sessionLocked:bool|None
    methods:tuple[str,...]
    coordinateSpace:Literal['screenshot-pixels']
    browser:Literal[False]


@解析数据类(错误=协议错误,容忍未知键=True)
class 动作:
    '动作已经送到原生调度'
    dispatched:bool
    foregroundChanged:bool|None|未出现=字段()


@解析数据类(错误=协议错误,容忍未知键=True)
class 悬停:
    '悬停走了哪条路线，以及是否请求了系统指针移动'
    dispatched:bool
    foregroundChanged:bool|None|未出现=字段()
    hoverRoute:悬停路线类型
    systemPointerMoved:bool


@解析数据类(错误=协议错误,容忍未知键=True)
class 显示:
    '后台恢复调度和采样到的前台变化'
    dispatched:bool
    foregroundChanged:bool|None
    windowId:str|None=字段(校验=是窗口标识)


@解析数据类(错误=协议错误,容忍未知键=True)
class 授权载荷:
    '原生身份。观察和输入之前就要准入'
    id:str=字段(校验=是摘要)
    name:str
    executablePath:str=字段(最小长度=1)
    persistable:bool


@解析数据类(错误=协议错误,容忍未知键=True)
class 授权:
    '原生应用选择结果里的授权部分'
    authorization:授权载荷


@解析数据类(错误=协议错误,容忍未知键=True)
class 应用程序:
    '选择成功后的进程身份'
    appHandle:str=字段(最小长度=1)
    pid:int|None=字段(最小值=1,最大值=进程上限)
    name:str
    bundleId:str|未出现=字段()
    running:bool


@解析数据类(错误=协议错误,容忍未知键=True)
class 运行应用程序:
    '辅助进程返回的正在运行的应用程序'
    pid:int|None=字段(最小值=1,最大值=进程上限)
    name:str
    id:str|None|未出现=字段()
    bundleId:str|None|未出现=字段()


@解析数据类(错误=协议错误,容忍未知键=True)
class 运行中应用:
    '已安装且正在运行'
    id:str=字段(最小长度=1)
    displayName:str
    path:str=字段(最小长度=1)
    isRunning:Literal[True]
    pid:int=字段(最小值=1,最大值=进程上限)


@解析数据类(错误=协议错误,容忍未知键=True)
class 已停止应用:
    '已安装且没有运行'
    id:str=字段(最小长度=1)
    displayName:str
    path:str=字段(最小长度=1)
    isRunning:Literal[False]


@解析数据类(错误=协议错误,容忍未知键=True)
class 动作模式:
    '一个动作的参数模式。原生提供方负责嵌套定义，这里只认外层骨架'
    type:Literal['object']
    properties:dict=字段(校验=是动作模式属性)
    required:tuple[str,...]=字段(校验=是动作模式必填)


def 窗口结果(输入值:object)->list:
    '校验当前窗口和它们的全局点边界'
    if not isinstance(输入值,list):
        raise 协议错误('原生结果无效')
    return [窗口项.解析(项).转字典() for 项 in 输入值]


def 状态结果(输入值:object)->dict:
    '带窗口和进程身份的观察'
    return 状态.解析(输入值).转字典()


def 原生截图结果(输入值:object)->dict:
    '宿主准备图像之前的原始 PNG'
    return 原生截图.解析(输入值).转字典()


def 截图结果(输入值:object)->dict:
    '编码后的模型请求图像'
    return 截图.解析(输入值).转字典()


def 能力结果(输入值:object)->dict:
    '报告权限，不打开系统权限对话框'
    return 能力.解析(输入值).转字典()


def 动作结果(输入值:object)->dict:
    '动作已经送到原生调度'
    return 动作.解析(输入值).转字典()


def 悬停结果(输入值:object)->dict:
    '悬停路线与系统指针移动'
    return 悬停.解析(输入值).转字典()


def 显示结果(输入值:object)->dict:
    '后台恢复调度和前台变化'
    return 显示.解析(输入值).转字典()


def 授权结果(输入值:object)->object:
    '原生身份，收成本包的授权对象'
    from .应用程序类型 import 应用程序授权
    收下=授权.解析(输入值).转字典()['authorization']
    return 应用程序授权(收下['id'],收下['name'],收下['executablePath'],收下['persistable'])


def 应用程序结果(输入值:object,允许空进程:bool=False)->dict:
    '选择成功后的进程身份。允许空进程时，尚未启动的选择可以没有 pid'
    记录=应用程序.解析(输入值)
    if 记录.pid is None and not 允许空进程:
        raise 协议错误('应用程序缺少进程身份')
    return 记录.转字典()


def 运行应用程序结果(输入值:object)->list:
    '辅助进程返回的正在运行的应用程序'
    if not isinstance(输入值,list):
        raise 协议错误('原生结果无效')
    return [运行应用程序.解析(项).转字典() for 项 in 输入值]


def 发现应用程序结果(输入值:object)->list:
    '已安装应用程序。正在运行和已停止的记录必须能区分'
    if not isinstance(输入值,list):
        raise 协议错误('原生结果无效')
    结果=[]
    for 项 in 输入值:
        try:
            结果.append(运行中应用.解析(项).转字典())
        except 协议错误:
            结果.append(已停止应用.解析(项).转字典())
    return 结果


def 动作名结果(输入值:object)->list:
    '元素公布的动作名数组；可以为空'
    if not isinstance(输入值,list) or any(not isinstance(项,str) for 项 in 输入值):
        raise 协议错误('动作名必须是字符串数组')
    return 输入值


def 动作模式结果(输入值:object)->dict:
    '一个动作的参数模式'
    return 动作模式.解析(输入值).转字典()
