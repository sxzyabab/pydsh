'拖放失败提示。源面板卸掉之后仍留在壳的覆盖层上'
from __future__ import annotations
from dataclasses import dataclass as 数据类
from collections.abc import Callable as 可调用
from pywebbridge.元素 import div
from ..ui_基础界面组件 import 吐司
from ..ui_基础界面组件 import 组件

__all__=['文件拖拽反馈','拖拽失败','读拖拽失败','失败变了']

失败变了='file-drag/changed'#文件拖拽装配广播


@数据类(frozen=True)
class 拖拽失败:
    '一条失败提示的序号与文字'
    序号:object
    文字:str


def 读拖拽失败(快照:object)->拖拽失败|None:
    '''失败源快照只在这里读一次。
    快照为 None 时没有失败。
    快照不是 dict 时抛 TypeError。
    sequence 缺席按 None；text 缺席或为 None 时是空串。
    '''
    if 快照 == None:
        return None
    if type(快照) is not dict:
        raise TypeError('失败快照必须是 dict')
    序号=快照.get('sequence')
    文字=快照.get('text')
    if 文字 is None:
        文字=''
    else:
        文字=str(文字)
    return 拖拽失败(序号=序号,文字=文字)


@数据类(frozen=True)
class 拖拽反馈规格:
    '失败提示的存储与关掉回调。关掉缺席时不通知业主'
    失败提示:dict
    关掉:可调用|None=None


def 读拖拽反馈规格(属性:object)->拖拽反馈规格:
    '份额只在这里读一次。失败提示缺席时抛 KeyError，宿主必须给'
    if type(属性) is not dict:
        raise TypeError('文件拖拽反馈份额必须是 dict')
    关掉=属性.get('dismiss')
    return 拖拽反馈规格(失败提示=属性['失败提示'],关掉=关掉)


class 文件拖拽反馈(组件):
    '源面板卸掉之后，失败提示仍留在壳的覆盖层上'
    必需份额=('失败提示',)
    __监听事件__=(失败变了,)

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只归一一次'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)

    def 读失败(自身)->拖拽失败|None:
        '当前这一条失败，没有就是 None'
        return 读拖拽失败(读拖拽反馈规格(自身.属性).失败提示['提示'])

    def 子组件(自身)->tuple:
        '一条吐司。序号进标识，新失败就是新的一条，计时从头开始'
        失败=自身.读失败()
        if 失败 is None:
            return ()
        规格=读拖拽反馈规格(自身.属性)
        return (('条'+str(失败.序号),吐司,{
            'text':失败.文字,
            'onDone':自身.结束回调(失败.序号,规格.关掉),
        }),)

    def 渲染(自身)->object:
        '外壳不占布局。吐司的坑放在这里，由渲染器安放'
        失败=自身.读失败()
        if 失败 is None:
            return div({'style':'display:contents'})
        坑=自身.取坑('条'+str(失败.序号))
        if 坑 is None:
            return div({'style':'display:contents'})
        return div({'style':'display:contents'},坑)

    def 结束回调(自身,序号:object,关掉:可调用|None)->可调用:
        '这一条的保持时间到头才通知业主。被新失败换掉的旧条计时不算'
        def 结束():
            '对得上序号才关掉'
            失败=自身.读失败()
            if 失败 is None or 失败.序号!=序号:
                return
            if 关掉 is not None:
                关掉()
        return 结束
