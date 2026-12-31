'隔离 HTML 文档的预览帧。帧由面板持有，面板只画一个定位坑位'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from uuid import uuid4
lazy from pywebbridge.元素 import div,iframe,p
lazy from ....工具.线程调度 import 线程调度器
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_侧边栏_右侧 import 页签变了
lazy from ...ui_设置 import 设置解析值变了,设置文档变了,设置命名空间变了
lazy from .引导 import 创建超文本文档
lazy from .打包 import 打包超文本
lazy from .读取相对 import 创建读取超文本相对
lazy from .基础文档 import 创建基础超文本文档
lazy from .样式_超文本体 import 样式模块,所有样式

__all__=['超文本体','超文本面板','新建超文本面板','样式模块','所有样式']


@数据类(frozen=True)
class 超文本帧:
    '这一轮是失败句还是一帧隔离文档'
    种类:str
    文档:object=None
    标题:object=None
    沙箱:object=None
    状态:object=None
    消息:object=None
    名称:object=None


def 超文本体(内容:dict,资源地址:str,关联读取:可调用)->超文本帧|None:
    '产出隔离 HTML 文档结构，或文本交付时无。打包或引导抛出的 Exception 变成失败状态，说明不含绝对路径'
    if 内容.get('kind')!='bytes':
        return None
    相对读=创建读取超文本相对(关联读取,资源地址)
    try:
        包=打包超文本(内容['data'],相对读)
        文档=创建超文本文档(包)
        return 超文本帧(
            种类='html-body',文档=文档,标题='HTML 文档预览',沙箱='allow-scripts',
        )
    except Exception:
        return 超文本帧(种类='html-status',状态='failed',消息='无法预览这份 HTML 文档')


def _键齐(属性:dict)->bool:
    '内容、地址、页签和关联读取都在才画'
    if 'content' not in 属性 or 'resourceAddress' not in 属性 or '页签' not in 属性:
        return False
    return 'readRelated' in 属性 or 'addResource' in 属性


class 超文本面板(组件):
    '隔离 HTML 文档。帧是命令式白名单里的那一处，面板只画定位坑位'
    __样式表__=所有样式
    必需份额=('页签','配置表单')
    需要页面能力=True#帧要这一页的创建元素与按 id 找坑
    __监听事件__=(页签变了,设置解析值变了,设置文档变了,设置命名空间变了)#页签或开发者工具开关变了就换帧

    def __init__(自身,属性:dict):
        '帧身份与挂载定时留在实例上'
        super().__init__(属性)
        自身.坑标识='dsh-html-preview-'+uuid4().hex
        自身.帧=None
        自身.定时=None
        自身.上次帧材料=None

    def 读帧材料(自身)->超文本帧|dict|None:
        '这一轮该拿哪种帧。状态句时没有帧'
        # 键不齐或不是字节就没有帧
        if not _键齐(自身.属性):
            return None
        内容=自身.属性['content']
        if 内容.get('kind')!='bytes':
            return None
        # 开发者工具关着时用静态基础文档
        交互=自身.属性['配置表单'].developerTools.已启用() is True
        if not 交互:
            try:
                静态=创建基础超文本文档(内容['data'])
            except Exception:
                return 超文本帧(种类='status',消息='无法预览这份 HTML 文档')
            标签=自身.属性['页签'].读()['tab']
            return {
                'kind':'frame',
                'title':'HTML 文档预览',
                'sandbox':'',
                'document':静态,
                'name':'dsh-sidebar-html-'+str(标签['id']),
            }
        # 开着时走打包后的隔离文档
        地址=自身.属性['resourceAddress']
        关联=自身.属性['readRelated'] if 'readRelated' in 自身.属性 else 自身.属性['addResource']
        模型=超文本体(内容,地址,关联)
        if 模型 is None:
            return None
        if 模型.种类=='html-status':
            return 超文本帧(种类='status',消息=模型.消息)
        return 超文本帧(
            种类='frame',标题=模型.标题,沙箱=模型.沙箱,文档=模型.文档,名称=None,
        )

    def 计算帧(自身,材料:超文本帧)->object:
        '帧只在这个类里建。srcdoc 换文档，属性每轮照写'
        属性={
            'class':'frame',
            'sandbox':材料.沙箱,
            'title':材料.标题,
            'data-html-preview':'',
            'data-dsh-css':样式模块,
            'srcdoc':材料.文档,
        }
        if 材料.名称 is not None:
            属性['name']=材料.名称
        return iframe(属性)

    def 摘帧(自身):
        '停定时并摘掉帧'
        if 自身.定时 is not None:
            自身.定时()
            自身.定时=None
        if 自身.帧 is not None:
            if getattr(自身.帧,'parentNode',None) != None:
                自身.帧.remove()
            自身.帧=None

    def 挂帧(自身,材料:超文本帧):
        '材料没变就放回原坑，变了就摘掉重建'
        材料键=(材料.文档,材料.沙箱,材料.标题,材料.名称)
        if 自身.帧 is not None and 自身.上次帧材料==材料键:
            自身.放进坑(自身.帧)
            return
        自身.摘帧()
        帧=自身.属性['页面能力'].会话.创建元素(自身.计算帧(材料))
        自身.帧=帧
        自身.上次帧材料=材料键
        自身.放进坑(帧)

    def 放进坑(自身,帧:object):
        '坑位要等这一轮刷新落到页面上，所以再排一拍去找它'
        if 自身.定时 is not None:
            自身.定时()
        def 找坑():
            '这一拍坑位已经在页面上。从自己的根里找，不碰整份文档'
            自身.定时=None
            if 自身.根 == None:
                return
            坑=自身.根.查询元素('#'+自身.坑标识)
            if 坑 == None:
                return
            if getattr(帧,'parentNode',None) != None:
                帧.remove()
            坑.追加子节点(帧)
        自身.定时=线程调度器.排微任务(找坑)

    def 渲染(自身)->object:
        '状态句或定位坑位。帧本身挂到坑位里，不进这棵描述'
        材料=自身.读帧材料()
        if 材料 is None:
            自身.摘帧()
            return div({'style':'display:contents'})
        if 材料.种类=='status':
            自身.摘帧()
            return p({'class':'status','role':'alert','data-dsh-css':样式模块},
                材料.消息)
        自身.挂帧(材料)
        return div({'style':'display:contents'},
            div({
                'id':自身.坑标识,
                'class':'frameSlot',
                'data-dsh-css':样式模块,
                'data-html-preview-slot':'',
                'style':{'display':'contents'},
            }),
        )

    def 拆除(自身):
        '先摘帧，再走基类'
        自身.摘帧()
        super().拆除()


def 新建超文本面板(属性:dict)->object|None:
    '调用点入口：只按属性交回组件实例'
    if not _键齐(属性):
        return None
    if 属性['content'].get('kind')!='bytes':
        return None
    return 超文本面板(属性)
