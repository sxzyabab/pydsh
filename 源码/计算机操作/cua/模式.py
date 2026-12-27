'交给模型的 JSON 模式：操作枚举、坐标与拖拽参数'
from __future__ import annotations
from .校验基元 import 修饰键表,按钮表,选择种类表,粘贴格式表
from .操作参数 import 像素说明,千分说明

__all__=[
    '对象模式','操作模式','坐标模式','带指针','带滚动','拖拽模式','请求模式',
    '字符串模式','整数模式','数字模式','布尔模式','修饰模式','按钮模式',
    '应用模式','窗口模式','元素模式','位移模式','绝对坐标模式','归一化坐标模式','状态模式',
    '像素说明','千分说明','位移说明',
]

位移说明='用有符号 32 位整数给出 [dx, dy]；x 向右为正，y 向下为正。moveBy 与 normalized 不能同时使用。'

def 对象模式(属性:dict,必填:list|None=None)->dict:
    '受支持的对象模式'
    节点={'type':'object','additionalProperties':False,'properties':属性}
    if 必填:
        节点['required']=必填
    return 节点

def 操作模式(方法:str,参数模式:dict)->dict:
    '一种方法的模型模式'
    return 对象模式({
        'method':{'type':'string','const':方法},
        'params':参数模式,
    },['method','params'])

字符串模式={'type':'string'}
整数模式={'type':'integer'}
数字模式={'type':'number'}
布尔模式={'type':'boolean'}
修饰模式={'type':'array','items':{'type':'string','enum':list(修饰键表)}}
按钮模式={'type':'string','enum':list(按钮表)}
应用模式=对象模式({'appHandle':字符串模式},['appHandle'])
窗口模式=对象模式({'appHandle':字符串模式,'windowId':整数模式},['appHandle','windowId'])
元素模式=对象模式({
    'appHandle':字符串模式,
    'windowId':整数模式,
    'snapshotId':字符串模式,
    'elementId':字符串模式,
},['appHandle','snapshotId','elementId'])
快照模式=元素模式#元素目标与快照同形，保留别名给已有调用点
位移模式=对象模式({
    'appHandle':字符串模式,
    'windowId':整数模式,
    'x':整数模式,
    'y':整数模式,
    'moveBy':{'type':'boolean','const':True,'description':位移说明},
},['appHandle','windowId','x','y','moveBy'])

def 坐标模式(归一化:bool,说明:str)->dict:
    '像素或窗口千分比坐标模式'
    端点模式=整数模式 if 归一化 else 数字模式#千分比是整数
    属性={
        'appHandle':字符串模式,
        'windowId':整数模式,
        'snapshotId':字符串模式,
        'x':端点模式,
        'y':端点模式,
        'normalized':{'type':'boolean','const':归一化,'description':说明},
    }
    必填=['appHandle','windowId','x','y']
    if 归一化:#千分比必须写出
        必填.append('normalized')
    return 对象模式(属性,必填)

def 带指针(基础:dict)->dict:
    '给目标模式加上可选指针字段'
    属性=dict(基础['properties'])
    属性['mouseButton']=按钮模式
    属性['clickCount']={'type':'integer','enum':[1,2]}
    属性['modifiers']=修饰模式
    return 对象模式(属性,基础.get('required'))

def 带滚动(基础:dict)->dict:
    '给坐标模式加上行增量'
    属性=dict(基础['properties'])
    属性['deltaLinesX']=整数模式
    属性['deltaLinesY']=整数模式
    必填=list(基础.get('required') or [])+['deltaLinesX','deltaLinesY']
    return 对象模式(属性,必填)

def 拖拽模式(归一化:bool,说明:str)->dict:
    '拖拽模式'
    端点模式=整数模式 if 归一化 else 数字模式
    属性={
        'appHandle':字符串模式,
        'windowId':整数模式,
        'snapshotId':字符串模式,
        'normalized':{'type':'boolean','const':归一化,'description':说明},
        'mouseButton':按钮模式,
        'modifiers':修饰模式,
        'fromX':端点模式,'fromY':端点模式,'toX':端点模式,'toY':端点模式,
    }
    必填=['appHandle','windowId','fromX','fromY','toX','toY']
    if 归一化:
        必填.append('normalized')
    return 对象模式(属性,必填)

绝对坐标模式=坐标模式(False,像素说明)
归一化坐标模式=坐标模式(True,千分说明)
状态模式=对象模式({
    'appHandle':字符串模式,
    'windowId':整数模式,
    'includeMenus':{'type':'boolean','description':'展开菜单内容；省略或 false 时只显示菜单栏条目。'},
    'details':{'type':'boolean','description':'包含标识、全局点边界和完整动作名。'},
},['appHandle'])
请求模式={
    'oneOf':[
        操作模式('getCapabilities',对象模式({})),
        操作模式('listApps',对象模式({})),
        操作模式('findApps',对象模式({'query':{'type':'string','description':'非空的名称、bundle 标识或应用程序绝对路径。'}},['query'])),
        操作模式('getApp',对象模式({'selector':字符串模式},['selector'])),
        操作模式('activate',应用模式),
        操作模式('show',对象模式({'appHandle':字符串模式,'windowId':整数模式},['appHandle'])),
        操作模式('listWindows',应用模式),
        操作模式('getState',状态模式),
        操作模式('hover',{'oneOf':[快照模式,绝对坐标模式,归一化坐标模式]}),
        操作模式('mouseMove',{'oneOf':[快照模式,绝对坐标模式,归一化坐标模式,位移模式]}),
        操作模式('click',{'oneOf':[带指针(快照模式),带指针(绝对坐标模式),带指针(归一化坐标模式)]}),
        操作模式('toggleMouse',对象模式({
            'appHandle':字符串模式,'windowId':整数模式,
            'mouseButton':按钮模式,'direction':{'type':'string','enum':['down','up']},
        },['appHandle','mouseButton','direction'])),
        操作模式('listActions',元素模式),
        操作模式('getActionSchema',对象模式({'action':字符串模式},['action'])),
        操作模式('performAction',对象模式({
            **元素模式['properties'],
            'action':字符串模式,
            'argument':{'type':['object','array','string','number','boolean','null']},
        },['appHandle','snapshotId','elementId','action'])),
        操作模式('invoke',元素模式),
        操作模式('sendKeyEvent',对象模式({
            'appHandle':字符串模式,'windowId':整数模式,'key':字符串模式,
            'direction':{'type':'string','enum':['down','up']},
            'useSystemInput':{'type':'boolean'},
        },['appHandle','key','direction'])),
        操作模式('setValue',对象模式({**元素模式['properties'],'value':{'type':['object','array','string','number','boolean','null']}},['appHandle','snapshotId','elementId','value'])),
        操作模式('selectText',对象模式({
            **元素模式['properties'],
            'text':字符串模式,
            'prefix':字符串模式,'suffix':字符串模式,
            'selectionType':{'type':'string','enum':list(选择种类表)},
        },['appHandle','snapshotId','elementId','text'])),
        操作模式('typeText',对象模式({'appHandle':字符串模式,'text':字符串模式},['appHandle','text'])),
        操作模式('paste',对象模式({'appHandle':字符串模式,'text':字符串模式,'format':{'type':'string','enum':list(粘贴格式表)}},['appHandle','text'])),
        操作模式('pressKey',对象模式({'appHandle':字符串模式,'windowId':整数模式,'key':字符串模式,'modifiers':修饰模式,'useSystemInput':{'type':'boolean'}},['appHandle','key'])),
        操作模式('scroll',{'oneOf':[带滚动(绝对坐标模式),带滚动(归一化坐标模式)]}),
        操作模式('drag',{'oneOf':[拖拽模式(False,像素说明),拖拽模式(True,千分说明)]}),
        操作模式('screenshot',窗口模式),
    ],
}
