'把观察到的截图像素或整数比例换算成原生窗口点'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .类型 import 协议错误

__all__=['窗口尺寸','窗口帧','计算机操作坐标']

@数据类(frozen=True)
class 窗口尺寸:
    '截图像素的宽和高'
    宽度:object
    高度:object

@数据类(frozen=True)
class 窗口帧:
    '一个窗口的点尺寸。截过图才有像素尺寸'
    宽度:object
    高度:object
    截图:object=None

class 计算机操作坐标:
    '只跟踪当前窗口几何和最近一次成功准备的截图'

    def __init__(自身):
        '每个应用程序句柄一张窗口表'
        自身._应用程序={}

    def 观察(自身,应用程序句柄:str,窗口列表:list,窗口标识:str|None=None):
        '窗口关闭或改变尺寸时让截图映射失效。省略窗口标识表示整份应用程序清单'
        先前=自身._应用程序.get(应用程序句柄)
        if 窗口标识 is None or 先前 is None:
            当前={}
        else:#范围观察保留其他窗口
            当前=dict(先前)
        if 窗口标识 is not None and not any(窗口['windowId']==窗口标识 for 窗口 in 窗口列表):
            当前.pop(窗口标识,None)
        for 窗口 in 窗口列表:
            宽度=窗口['bounds']['width']
            高度=窗口['bounds']['height']
            旧帧=先前.get(窗口['windowId']) if 先前 is not None else None
            if 旧帧 is not None and 旧帧.宽度==宽度 and 旧帧.高度==高度:#尺寸没变就留住截图
                当前[窗口['windowId']]=旧帧
            else:
                当前[窗口['windowId']]=窗口帧(宽度,高度)
        自身._应用程序[应用程序句柄]=当前

    def 截图(自身,应用程序句柄:str,窗口标识:str,边界:dict,图像:dict):
        '把交给模型的那张图钉在原生窗口尺寸上'
        窗口帧表=自身._应用程序.get(应用程序句柄)
        if 窗口帧表 is None:
            窗口帧表={}
            自身._应用程序[应用程序句柄]=窗口帧表
        窗口帧表[窗口标识]=窗口帧(
            边界['width'],边界['height'],
            窗口尺寸(图像['width'],图像['height']),
        )

    def 参数(自身,请求:dict)->dict:
        '在发到原生之前把已准入的坐标换算一次，并去掉只给宿主用的坐标选项'
        参数=请求['params']
        原生=dict(参数)
        if 参数.get('moveBy') is True:#位移是原生点增量，不换算
            原生.pop('moveBy',None)
            return 原生
        if 'x' not in 参数 and 'fromX' not in 参数:
            return 原生
        窗口帧表=自身._应用程序.get(参数['appHandle'])
        窗口帧=None if 窗口帧表 is None else 窗口帧表.get(参数['windowId'])
        if 窗口帧 is None or 窗口帧.宽度<=0 or 窗口帧.高度<=0:
            raise 协议错误('输入坐标之前请先读取新的窗口状态')
        归一化=参数.get('normalized') is True
        if not 归一化 and 窗口帧.截图 is None:
            raise 协议错误('使用绝对像素坐标之前请先截取新的截图')
        def 换算(数值:int|float,轴:str)->int|float:
            '把一个轴从像素或千分比换成窗口点'
            图=窗口帧.截图
            if 轴=='width':
                窗=窗口帧.宽度
                像素=窗 if 图 is None else 图.宽度
            else:
                窗=窗口帧.高度
                像素=窗 if 图 is None else 图.高度
            if 归一化:#千分比，端点 999 仍落在窗口内
                return min(数值/1000*窗,max(0,窗-1))
            if 数值>=像素:
                raise 协议错误('坐标超出了最近一次截图')
            return 数值*窗/像素
        原生.pop('normalized',None)#宿主选项不发给原生
        if 'x' in 参数:
            原生['x']=换算(参数['x'],'width')
            原生['y']=换算(参数['y'],'height')
        else:
            原生['fromX']=换算(参数['fromX'],'width')
            原生['fromY']=换算(参数['fromY'],'height')
            原生['toX']=换算(参数['toX'],'width')
            原生['toY']=换算(参数['toY'],'height')
        return 原生
