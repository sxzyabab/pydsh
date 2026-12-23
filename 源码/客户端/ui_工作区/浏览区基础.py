'浏览区共用的水位、查询净化、骨架、视图选项菜单与空会话'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
from pywebbridge.元素 import button,div,span
from ..ui_基础界面组件 import 菜单
from ..ui_基础界面组件 import 图标
from ..ui_基础界面组件 import 组件
from .存储 import 浏览状态变了
from .样式_浏览区 import 样式模块,所有样式
if 仅类型检查:
    from pywebbridge import JavaScript对象
    from pywebbridge.元素 import 元素

__all__=[
    '搜索等待毫秒','搜索上限码元','水位基数','水位自动上限',
    '净化查询','水位行','所需水位','会话拖顺序','一列骨架',
    '视图选项菜单','空会话',
]

搜索等待毫秒=250#停止键入后向宿主检索的等待
搜索上限码元=500#宿主检索协议的单次查询上限，单位是 UTF-16 码元
水位基数=5#每组默认显示的非空白会话条数
水位自动上限=50#水位自动抬升时最多看到的非空白会话条数


@数据类(frozen=True)
class 水位切片:
    '这一水位里看得见的行，以及还藏着的条数'
    可见行:list
    隐藏数:int


@数据类(frozen=True)
class 拖落点:
    '拖动时准备插入的行和上下半'
    标识:object
    半边:str


@数据类(frozen=True)
class 会话拖状态:
    '一次会话行拖动：哪一组、哪一条、是否置顶、当前落点'
    账本键:object
    会话标识:object
    置顶:object
    落点:object

分组表=(('workspace','按工作区','folder-close-16'),
    ('workspace-tree','按工作区树','tree-corner-8x10'),
    ('flat','单列表','checklist-14'))
排序表=(('manual','手动排序','list-pen-16'),('updated','最近更新','chevron-down-14'))
筛选表=(('default','隐藏已归档','archive-20'),
    ('show','全部对话（显示已归档）','queue-14'),
    ('only','仅显示已归档','archive-20'))


def 净化查询(值:str)->str:
    '去掉空字符，并按 UTF-16 码元截到协议上限'
    文=值.replace('\0','')
    if len(文)<=搜索上限码元:
        return 文
    尾=搜索上限码元
    末=ord(文[尾-1])
    下=ord(文[尾]) if 尾<len(文) else 0
    if 0xD800<=末<=0xDBFF and 0xDC00<=下<=0xDFFF:
        尾=尾-1
    return 文[:尾]


def 水位行(会话列:list,水位:int|float)->水位切片:
    '空白都留，非空白只留水位条'
    计数=0
    行=[]
    for 会话 in 会话列:
        if 会话.get('blank') is True:
            行.append(会话)
            continue
        计数=计数+1
        if 计数<=水位:
            行.append(会话)
    return 水位切片(可见行=行,隐藏数=len(会话列)-len(行))


def 所需水位(会话列:list,当前:object,揭示号:object)->int:
    '进行中、有待处理、完成未读、当前或要揭示的行，把水位抬到它'
    下标=0
    需要=0
    for 会话 in 会话列:
        if 会话.get('blank') is True:
            continue
        下标=下标+1
        注目=下标<=水位自动上限 and (
            会话['running'] or 会话['runningSubagentCount']>0
            or 会话.get('pendingInteraction') is not None
            or 会话['completed'] or 会话['id']==当前
        )
        if 注目 or 会话['id']==揭示号:
            需要=下标
    return 需要


def 会话拖顺序(顺序:list,行列表:list,拖:会话拖状态,落在:拖落点)->list|None:
    '在完整账本里移动，藏着的成员留在原位。不能落就返回 None'
    # 找到源和落点，空白、置顶不同或账本里没有就放弃
    源=None
    目标=None
    for 行 in 行列表:
        if 行['id']==拖.会话标识:
            源=行
        if 行['id']==落在.标识:
            目标=行
    if 源 is None or 目标 is None or 源['blank'] is True:
        return None
    if 源['pinned']!=拖.置顶 or 目标['pinned']!=拖.置顶:
        return None
    if 源['id']==目标['id'] or 源['id'] not in 顺序 or 目标['id'] not in 顺序:
        return None
    # 只在同一置顶段里算插入位置
    段=[行 for 行 in 行列表 if 行['pinned']==拖.置顶]
    源下标=None
    for 序,行 in enumerate(段):
        if 行['id']==源['id']:
            源下标=序
            break
    if 源下标 is None:
        return None
    去掉=[行 for 行 in 段 if 行['id']!=源['id']]
    插入=None
    for 序,行 in enumerate(去掉):
        if 行['id']==目标['id']:
            插入=序+(1 if 落在.半边=='after' else 0)
            break
    if 插入 is None or 插入==源下标:
        return None
    # 按落点半边插回账本
    下一=[标识 for 标识 in 顺序 if 标识!=源['id']]
    目标下标=下一.index(目标['id'])
    下一.insert(目标下标+(1 if 落在.半边=='after' else 0),源['id'])
    return 下一


def 骨架行()->元素:
    '一行骨架：圆点和两条灰条。整行一次描述'
    return div({'class':'skeletonRow','data-dsh-css':样式模块,'aria-hidden':'true'},
        span({'data-dsh-css':样式模块,'class':'skeletonDot'}),
        span({'data-dsh-css':样式模块,'class':'skeletonBars'},
            span({'data-dsh-css':样式模块,'class':'skeletonBar'}),
            span({'data-dsh-css':样式模块,'class':'skeletonBar skeletonBarWide'}),
        ),
    )


def 一列骨架(条数:int)->list:
    '若干行骨架'
    return [骨架行() for _ in range(条数)]


class 视图选项菜单(组件):
    '分组方式、排序方式与归档筛选。菜单开着时锚钮被收进菜单根'
    __样式表__=所有样式
    __监听事件__=(浏览状态变了,)
    必需份额=('存储',)

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '开合留在实例上'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.开=False

    def 计算锚钮(自身)->元素:
        '视图选项的图标钮。菜单开着时它是菜单的锚'
        return button({
            'type':'button','class':'iconButton wide','data-dsh-css':样式模块,
            'aria-label':'视图选项','aria-expanded':'true' if 自身.开 else 'false',
            '被点击时':自身.切换,
        },图标('panel-left-16',{'size':16}))

    def 子组件(自身):
        '菜单开着才声明。条目按这一轮的存储快照现算'
        if 自身.开 is not True:
            return
        yield ('菜单',菜单,{
            'open':True,
            'anchor':自身.计算锚钮(),
            'items':自身.条目(),
            'onSelect':自身.选,
            'onClose':自身.关掉,
            'align':'end',
            'compact':True,
        })

    def 条目(自身)->list:
        '视图选项的三段条目。选中项由存储快照决定'
        查看=自身.属性['存储'].读快照()
        选中=[查看.分组,查看.排序,'筛选:'+查看.归档筛选]
        行=[{'type':'label','id':'group-by','text':'分组方式'}]
        for 标识,文,图标名 in 分组表:
            行.append({'id':标识,'label':文,'icon':图标(图标名,{'size':16})})
        行.append({'type':'separator','id':'order-by-separator'})
        行.append({'type':'label','id':'order-by','text':'排序方式'})
        for 标识,文,图标名 in 排序表:
            行.append({'id':标识,'label':文,'icon':图标(图标名,{'size':16})})
        行.append({'type':'separator','id':'filter-by-separator'})
        行.append({'type':'label','id':'filter-by','text':'筛选会话'})
        for 筛选,文,图标名 in 筛选表:
            行.append({'id':'筛选:'+筛选,'label':文,'icon':图标(图标名,{'size':16})})
        for 条 in 行:
            if 条.get('id') in 选中:
                条['selected']=True
        return 行

    def 渲染(自身)->元素:
        '关着时就是那一颗锚钮，开着时锚钮随菜单根走'
        坑=自身.取坑('菜单')
        return 自身.计算锚钮() if 坑 is None else 坑

    def 切换(自身,_事件:JavaScript对象|None=None):
        '打开或关掉'
        自身.开=自身.开 is not True
        自身.刷新()

    def 关掉(自身):
        '关掉菜单'
        if 自身.开 is not True:
            return
        自身.开=False
        自身.刷新()

    def 选(自身,标识:str):
        '写存储并关掉'
        存储=自身.属性['存储']
        if 标识 in ('workspace','workspace-tree','flat'):
            存储.设分组(标识)
        elif 标识 in ('manual','updated'):
            存储.设排序(标识,{})
        elif 标识.startswith('筛选:'):
            存储.设归档筛选(标识[3:])
        自身.关掉()


class 空会话(组件):
    '没有会话。只看归档时给出回到其它会话的按钮'
    __样式表__=所有样式
    必需份额=('仅归档','离开归档')

    def 渲染(自身)->元素:
        '图标、一句说明和可选的回去按钮'
        仅归档=自身.属性['仅归档'] is True
        子=[图标('archive-20' if 仅归档 else 'queue-14',{'size':24})]
        子.append(div({},'暂无已归档会话' if 仅归档 else '暂无会话'))
        if 仅归档:
            子.append(button({
                'data-dsh-css':样式模块,'class':'emptyAction','type':'button',
                '被点击时':自身.离开归档,
            },'查看其他会话'))
        return div({
            'class':'emptyState','data-dsh-css':样式模块,'data-row-key':'empty',
        },*子)

    def 离开归档(自身,_事件:JavaScript对象|None=None):
        '回到默认筛选'
        自身.属性['离开归档']()
