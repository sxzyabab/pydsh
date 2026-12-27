'模型操作的参数字段表、操作登记与请求准入'
from __future__ import annotations
from collections.abc import Callable as 可调用
from .校验基元 import (
    字段,非空字符串,任意字符串,标识检查,非负整数检查,检查真,检查假,检查枚举,检查修饰键,检查点击次数,
    检查查询,检查布尔,检查字符串,任意数检查,对象结果,检查对象,检查联合,请求问题消息,参数错误,问题,收到类型,
    按钮表,选择种类表,粘贴格式表,归一化点检查,点检查,滚动检查,
)

__all__=[
    '应用字段','窗口字段','快照字段','坐标字段','拖拽字段','指针字段','滚动字段',
    '操作表','登记操作','空参数','参数检查','联合检查','尝试请求','请求',
    '像素说明','千分说明','坐标方法','剥离已退役坐标选项','任意值检查','检查任意值',
]

像素说明='省略或 false 时，使用本工具最近一次截图里的像素。'
千分说明='使用窗口宽高的整数千分比，范围 0 到 999。'
坐标方法=('hover','mouseMove','click','drag','scroll')#接受坐标目标的方法

应用字段={
    'appHandle':字段(非空字符串,期望='string'),
}
窗口字段={
    'appHandle':字段(非空字符串,期望='string'),
    'windowId':字段(标识检查,期望='number'),
}
快照字段={
    'appHandle':字段(非空字符串,期望='string'),
    'snapshotId':字段(非空字符串,期望='string'),
    'elementId':字段(非空字符串,期望='string'),
}

def 坐标字段(归一化:bool)->dict:
    '绝对像素或窗口千分比坐标'
    坐标检查=归一化点检查 if 归一化 else 点检查
    规格={
        'appHandle':字段(非空字符串,期望='string'),
        'windowId':字段(标识检查,期望='number'),
        'snapshotId':字段(非空字符串,必填=False,期望='string'),
        'x':字段(坐标检查,期望='number'),
        'y':字段(坐标检查,期望='number'),
    }
    if 归一化:#千分比必须显式打开
        规格['normalized']=字段(检查真,期望='boolean',字面=True)
    else:#省略或假表示像素
        规格['normalized']=字段(检查假,必填=False,期望='boolean',字面=False)
    return 规格

def 拖拽字段(归一化:bool)->dict:
    '同一窗口内的拖拽端点'
    坐标检查=归一化点检查 if 归一化 else 点检查
    规格={
        'appHandle':字段(非空字符串,期望='string'),
        'windowId':字段(标识检查,期望='number'),
        'snapshotId':字段(非空字符串,必填=False,期望='string'),
        'fromX':字段(坐标检查,期望='number'),
        'fromY':字段(坐标检查,期望='number'),
        'toX':字段(坐标检查,期望='number'),
        'toY':字段(坐标检查,期望='number'),
        'mouseButton':字段(检查枚举(按钮表),必填=False,期望='string'),
        'modifiers':字段(检查修饰键,必填=False,期望='array'),
    }
    if 归一化:
        规格['normalized']=字段(检查真,期望='boolean',字面=True)
    else:
        规格['normalized']=字段(检查假,必填=False,期望='boolean',字面=False)
    return 规格

def 指针字段(基础:dict)->dict:
    '在一份目标上加上可选按钮、次数和修饰键'
    规格=dict(基础)
    规格['mouseButton']=字段(检查枚举(按钮表),必填=False,期望='string')
    规格['clickCount']=字段(检查点击次数,必填=False,期望='number')
    规格['modifiers']=字段(检查修饰键,必填=False,期望='array')
    return 规格

def 滚动字段(归一化:bool)->dict:
    '坐标加上两个轴向的行增量'
    规格=坐标字段(归一化)
    规格['deltaLinesX']=字段(滚动检查,期望='number')
    规格['deltaLinesY']=字段(滚动检查,期望='number')
    return 规格

def 检查任意值(输入值:object,路径:list)->list:
    '任意 JSON 值都收下'
    return []

任意值检查=检查任意值

操作表={}

def 登记操作(方法:str,检查:可调用):
    '登记一种模型操作的参数检查'
    操作表[方法]=检查

def 空参数(参数:object,路径:list)->tuple:
    '没有参数'
    return 对象结果(参数,路径,{})

def 参数检查(字段表:dict)->可调用:
    '固定对象参数'
    def 检查(参数:object,路径:list)->tuple:
        '检查这一组字段'
        return 对象结果(参数,路径,字段表)
    return 检查

def 联合检查(分支列表:list)->可调用:
    '参数是若干对象支之一'
    def 检查(参数:object,路径:list)->tuple:
        '检查联合'
        return 检查联合(参数,路径,分支列表)
    return 检查

登记操作('getCapabilities',空参数)
登记操作('listApps',空参数)
登记操作('findApps',参数检查({'query':字段(检查查询,期望='string')}))
登记操作('getApp',参数检查({'selector':字段(非空字符串,期望='string')}))
登记操作('activate',参数检查(应用字段))
登记操作('show',参数检查({
    'appHandle':字段(非空字符串,期望='string'),
    'windowId':字段(标识检查,必填=False,期望='number'),
}))
登记操作('listWindows',参数检查(应用字段))
登记操作('getState',参数检查({
    'appHandle':字段(非空字符串,期望='string'),
    'windowId':字段(标识检查,必填=False,期望='number'),
    'includeMenus':字段(检查布尔,必填=False,期望='boolean'),
    'details':字段(检查布尔,必填=False,期望='boolean'),
}))
登记操作('hover',联合检查([快照字段,坐标字段(False),坐标字段(True)]))
登记操作('mouseMove',联合检查([快照字段,坐标字段(False),坐标字段(True)]))
登记操作('click',联合检查([指针字段(快照字段),指针字段(坐标字段(False)),指针字段(坐标字段(True))]))
登记操作('toggleMouse',参数检查({
    'appHandle':字段(非空字符串,期望='string'),
    'windowId':字段(标识检查,必填=False,期望='number'),
    'mouseButton':字段(检查枚举(按钮表),期望='string'),
    'direction':字段(检查枚举(('down','up')),期望='string'),
}))
登记操作('listActions',参数检查({
    'appHandle':字段(非空字符串,期望='string'),
    'windowId':字段(标识检查,必填=False,期望='number'),
    'snapshotId':字段(非空字符串,期望='string'),
    'elementId':字段(非空字符串,期望='string'),
}))
登记操作('getActionSchema',参数检查({'action':字段(非空字符串,期望='string')}))
登记操作('performAction',参数检查({
    'appHandle':字段(非空字符串,期望='string'),
    'windowId':字段(标识检查,必填=False,期望='number'),
    'snapshotId':字段(非空字符串,期望='string'),
    'elementId':字段(非空字符串,期望='string'),
    'action':字段(非空字符串,期望='string'),
    'argument':字段(任意值检查,必填=False,期望='value'),
}))
登记操作('invoke',参数检查({
    'appHandle':字段(非空字符串,期望='string'),
    'windowId':字段(标识检查,必填=False,期望='number'),
    'snapshotId':字段(非空字符串,期望='string'),
    'elementId':字段(非空字符串,期望='string'),
}))
登记操作('sendKeyEvent',参数检查({
    **应用字段,
    'windowId':字段(标识检查,必填=False,期望='number'),
    'key':字段(非空字符串,期望='string'),
    'direction':字段(检查枚举(('down','up')),期望='string'),
    'useSystemInput':字段(检查布尔,必填=False,期望='boolean'),
}))
登记操作('setValue',参数检查({
    **快照字段,
    'value':字段(任意值检查,期望='value'),
}))
登记操作('selectText',参数检查({
    **快照字段,
    'text':字段(非空字符串,期望='string'),
    'prefix':字段(任意字符串,必填=False,期望='string'),
    'suffix':字段(任意字符串,必填=False,期望='string'),
    'selectionType':字段(检查枚举(选择种类表),必填=False,期望='string'),
}))
登记操作('typeText',参数检查({
    **应用字段,
    'text':字段(任意字符串,期望='string'),
}))
登记操作('paste',参数检查({
    **应用字段,
    'text':字段(任意字符串,期望='string'),
    'format':字段(检查枚举(粘贴格式表),必填=False,期望='string'),
}))
登记操作('pressKey',参数检查({
    **应用字段,
    'key':字段(非空字符串,期望='string'),
    'modifiers':字段(检查修饰键,必填=False,期望='array'),
}))
登记操作('scroll',联合检查([滚动字段(False),滚动字段(True)]))
登记操作('drag',联合检查([拖拽字段(False),拖拽字段(True)]))
登记操作('screenshot',参数检查(窗口字段))

已退役坐标选项='relative'#改名前的千分比开关，只在准入处认出来给迁移提示
坐标选项替换提示='请改用 normalized 表示窗口坐标'

def 剥离已退役坐标选项(输入值:dict)->dict|str:
    '''处理改名前的 relative 选项：省略或 false 视同没有，其余交回迁移提示。

    返回剥离后的请求，或一句拒绝说明。'''
    if 输入值.get('method') not in 坐标方法:
        return 输入值
    参数=输入值.get('params')
    if not isinstance(参数,dict) or 已退役坐标选项 not in 参数:
        return 输入值
    退役值=参数[已退役坐标选项]
    if 退役值 is not False and 退役值 is not None:
        return 坐标选项替换提示
    剩余=dict(参数)
    del 剩余[已退役坐标选项]
    return {**输入值,'params':剩余}

def 尝试请求(输入值:object)->tuple:
    '校验模型操作。成功时返回收下的对象，失败时返回问题'
    if not isinstance(输入值,dict):
        return False,None,[问题('invalid_type',[],'输入无效：期望 object，收到 '+收到类型(输入值))]
    剥离结果=剥离已退役坐标选项(输入值)
    if isinstance(剥离结果,str):
        return False,None,[问题('invalid_value',['params',已退役坐标选项],剥离结果)]
    输入值=剥离结果
    问题列表=[]
    多余=[字段键 for 字段键 in 输入值 if 字段键 not in ('method','params')]
    if len(多余)>0:#宿主字段不能从模型参数进来
        问题列表.append(问题('unrecognized_keys',[],'',多余))
    if 'method' not in 输入值:
        问题列表.append(问题('invalid_type',['method'],'输入无效：期望 string，收到 undefined'))
        方法=None
    else:
        方法=输入值['method']
        if not isinstance(方法,str) or 方法 not in 操作表:
            问题列表.append(问题('invalid_value',['method'],'判别值无效'))
            方法=None
    if 'params' not in 输入值:
        问题列表.append(问题('invalid_type',['params'],'输入无效：期望 object，收到 undefined'))
    elif 方法 is not None:
        子问题,结果=操作表[方法](输入值['params'],['params'])
        if len(问题列表)==0 and len(子问题)==0:
            return True,{'method':方法,'params':结果},[]
        return False,None,问题列表+子问题
    return False,None,问题列表

def 请求(输入值:object)->dict:
    '校验并返回模型操作'
    成功,数据,问题列表=尝试请求(输入值)
    if not 成功:
        raise 参数错误(请求问题消息(问题列表) or '请求无效')
    return 数据
