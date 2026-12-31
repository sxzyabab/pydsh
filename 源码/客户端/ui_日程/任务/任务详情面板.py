'任务详情面板：页签、原会话、运行记录、草稿和保存'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import aside,button,div,footer,p,span,元素
lazy from ...ui_基础界面组件 import 按钮,胶囊所有样式 as 胶囊样式表
lazy from ...ui_基础界面组件 import 模态
lazy from ...ui_基础界面组件 import 锚名工具
lazy from ...ui_基础界面组件 import 组件
lazy from ...ui_基础界面组件 import 具名图标
lazy from ...ui_基础界面组件 import 权限画稿
lazy from ..选择器.目录反馈 import 目录反馈
lazy from ..选择器.目录源 import 目录变了
lazy from ..选择器.相对时钟 import 现在毫秒,安装相对时钟
lazy from ..装配.投递历史 import 投递历史
lazy from ..装配.会话链接 import 会话链接状态,会话标签
lazy from ..日程.日程格式 import 日程格式工具,日程记录
lazy from ....工具.时间 import 时区工具
lazy from ..样式_任务管理页 import 样式模块,所有样式
lazy from .任务菜单 import 任务菜单,菜单项
lazy from .任务时刻 import 时刻失败码
lazy from ..选择器.日期选择 import 日期视图,日期点
lazy from ..选择器.时钟选择 import 底时钟,时钟光标
lazy from .任务详情规则 import (
    任务详情规则页,
    规则草稿,
    保存请求,
    会话提示,
)

__all__=['任务详情']

会话列表变了='session/list-changed'#会话列表源换值后广播


class 任务详情(任务详情规则页, 组件):
    '规则页可改名字、内容和时刻。删除要先确认'
    __样式表__=(*所有样式,*胶囊样式表)
    必需份额=('task',)
    __监听事件__=(会话列表变了,目录变了)#两者变了都刷新自己，目录换了子份额才跟着换

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存本地草稿与开合。节点全由描述给出'
        合并=dict(属性 or {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.存下=None#保存过的一份，取消时回到它
        自身.显示=None#这一轮可编辑的一份
        自身.身份=None
        自身.失败=None
        自身.待定=False
        自身.已确认删除=False
        自身.已通知删除=False
        自身.菜单开=False
        自身.重复开=False
        自身.时区开=False
        自身.时区查询=''
        自身.日期开=False
        自身.时间开=False
        自身.日期视图=None
        自身.时钟光标=时钟光标(列=0,格=0)
        自身.日期锚名=锚名工具.新锚名('日期触发')
        自身.时钟锚名=锚名工具.新锚名('时钟触发')
        自身.现在=None
        自身.停时钟=None

    def 渲染(自身)->元素:
        '这一轮的侧栏、保存条'
        #已删且还没通知时先告诉业主
        自身.同步草稿()
        自身.走时钟()
        属性=自身.属性
        任务=属性['task']
        脏=自身.显示.比较键()!=自身.存下.比较键()
        已删=自身.是已删()
        if 已删 and not 自身.已通知删除 and callable(属性.get('onDeleted')):
            自身.已通知删除=True
            属性['onDeleted']()
        忙=自身.算忙()
        #看规则时才算下次运行、原会话和本机时区
        看规则=属性.get('tab')=='rule' and not 已删
        两段=None
        if 看规则 and 任务.状态=='active':
            两段=日程格式工具.下次运行两段(任务.计划于,自身.现在)
        链接=自身.算链接(看规则,任务)
        系统时区=None
        if 看规则 and 自身.显示.种类 not in ('every','rrule'):
            系统时区=时区工具.本机时区名()
        滚子=[目录反馈(属性.get('status'),True,属性.get('onRetry'))]
        #记录页接上投递坑；有未保存修改且未结束时加保存条
        if 看规则:
            for 块 in 自身.画规则(任务,自身.显示,忙,两段,系统时区):
                滚子.append(块)
        if 属性.get('tab')=='records' and not 已删:
            记录坑=自身.取坑('记录')
            if 记录坑 is not None:
                滚子.append(记录坑)
        滚=div({'class':'detailScroll','data-dsh-css':样式模块},*滚子)
        侧子=[自身.画条(任务,忙,链接),滚]
        if 脏 and not 已删 and 任务.状态!='inactive':
            存文='保存中…' if 自身.待定 else '保存修改'
            侧子.append(footer(
                {'class':'saveFooter','data-dsh-css':样式模块},
                span({'class':'saveNotice','data-dsh-css':样式模块},'有未保存的修改'),
                按钮(禁用=自身.待定,子节点='取消',按下=自身.取消),
                按钮(变体='primary',禁用=自身.待定 or not 脏,子节点=存文,按下=自身.保存),
            ))
        if callable(属性.get('onEditState')):
            属性['onEditState'](任务 if 自身.待定 or 自身.失败 or 自身.已确认删除 else None)
        确认坑=自身.取坑('删除确认')
        if 确认坑 is not None:
            侧子.append(确认坑)
        return aside({
            'class':'detail',
            'data-dsh-css':样式模块,
            'id':属性.get('id') or '',
            'tabindex':'-1',
            'aria-label':'任务详情',
        },*侧子)

    def 子组件(自身)->tuple:
        '记录页开着才有投递历史；删除确认开着才有一层模态。日期与时钟面板是纯描述'
        自身.同步草稿()
        属性=自身.属性
        任务=属性['task']
        已删=自身.是已删()
        声明=[]
        if 属性.get('tab')=='records' and not 已删:
            声明.append(('记录',投递历史,{
                'id':任务.标识,
                'sessionId':任务.会话标识,
                'timeZone':任务.规则时区(),
                'loadHistory':属性.get('loadHistory'),
            }))
        if 属性.get('authoritative') is True and 属性.get('confirmId')==任务.标识:
            声明.append(('删除确认',模态,{
                'open':True,
                'title':'删除此任务？',
                'description':'任务将停止触发，并连同其已保存的任务运行记录一并删除。原会话及其消息仍然保留；已排队的消息不会被撤回。',
                'closeLabel':'关闭删除确认',
                'onClose':自身.关确认,
                'class':'confirmDialog',
                'children':任务.标题,
                'footer':按钮(
                    附加类='deleteButton',禁用=自身.算忙(),
                    子节点='确认删除',按下=自身.确认删除,
                ),
            }))
        return tuple(声明)

    def 是已删(自身)->bool:
        '已经确认删除、目录还没删掉这一条'
        权威=自身.属性.get('authoritative') is True
        return 自身.已确认删除 and not 权威

    def 算忙(自身)->bool:
        '删除中或目录还在读'
        任务=自身.属性['task']
        if 任务.标识 in (自身.属性.get('deleting') or ()):
            return True
        return 自身.属性.get('status')=='loading'

    def 算链接(自身,看规则:bool,任务:日程记录)->tuple|None:
        '不在这条会话里面才显示原会话'
        if not 看规则 or 自身.属性.get('withinSession')==任务.会话标识:
            return None
        会话快照=自身.属性['会话面'].list.取快照()
        工作区=自身.属性['工作区注册表'].读列表()
        状态=会话链接状态(任务.会话标识,会话快照,工作区)
        标签=会话标签(任务.会话标识,会话快照)
        return (状态,标签.有标题,标签.文本)

    def 同步草稿(自身):
        '换了任务就重置草稿、失败与删除确认'
        任务=自身.属性['task']
        身份=str(任务.会话标识)+'\0'+任务.标识
        if 自身.身份==身份 and 自身.显示 is not None:
            return
        值=规则草稿.从记录(任务)
        自身.存下=值
        自身.显示=值
        自身.身份=身份
        自身.失败=None
        自身.待定=False
        自身.已确认删除=False
        自身.已通知删除=False

    def 改显示(自身,显示:规则草稿):
        '换这一轮可编辑的一份并重画'
        自身.显示=显示
        自身.刷新()

    def 走时钟(自身):
        '相对时间要跟着走。时钟只装一次，拆除时停'
        if 自身.现在 is None:
            自身.现在=现在毫秒()
        if 自身.停时钟 is not None:
            return
        def 到点():
            '相对时间走动'
            自身.现在=现在毫秒()
            自身.刷新()
        自身.停时钟=安装相对时钟(到点)

    def 画条(自身,任务:日程记录,忙:bool,链接:tuple|None)->div:
        '页签、原会话、更多和关闭'
        #规则与运行记录两颗页签
        页签子=[]
        for 值,标签键 in (('rule','规则'),('records','任务运行记录')):
            页签子.append(button({
                'type':'button',
                'class':'detailTab',
                'data-dsh-css':样式模块,
                'role':'tab',
                'data-detail-tab':值,
                'aria-selected':'true' if 自身.属性.get('tab')==值 else 'false',
                '被点击时':自身.绑页(值),
            },标签键))
        #原会话和更多菜单；业主给了关闭才加关闭钮
        动作子=自身.画会话(任务,链接)
        动作子.append(任务菜单(button({
            'type':'button',
            'class':'detailIconButton',
            'data-dsh-css':样式模块,
            'aria-label':'自动化任务操作',
            'title':'自动化任务操作',
            '被点击时':自身.点击_更多按钮,
        },具名图标.省略16({})),自身.菜单开,[菜单项(
            标识='delete',
            标签='正在删除…' if 忙 else '删除任务',
            禁用=忙 or 自身.属性.get('authoritative') is not True,
            危险=True,
        )],onSelect=自身.点击_删除按钮,对齐='end'))
        if callable(自身.属性.get('onClose')):
            动作子.append(button({
                'type':'button',
                'class':'detailIconButton',
                'data-dsh-css':样式模块,
                'aria-label':'关闭详情',
                '被点击时':自身.属性['onClose'],
            },具名图标.关闭16({})))
        return div(
            {'class':'detailTabsBar','data-dsh-css':样式模块},
            div({
                'class':'detailTabs',
                'data-dsh-css':样式模块,
                'role':'tablist',
                'aria-label':'任务详情视图',
            },*页签子),
            div({'class':'detailActions','data-dsh-css':样式模块},*动作子),
        )

    def 画会话(自身,任务:日程记录,链接:tuple|None)->list:
        '不在这条会话里面才显示原会话。打不开时补一句原因'
        if 链接 is None:
            return []
        状态,有标题,标题文=链接
        if 有标题:
            无障碍名='关联会话 '+标题文+'：打开原会话'
        else:
            无障碍名='关联会话：打开原会话'
        钮属性={
            'type':'button',
            'class':'linkedSession',
            'data-dsh-css':样式模块,
            'aria-label':无障碍名,
            '被点击时':自身.绑打开会话(任务),
        }
        if 状态!='available':
            钮属性['disabled']=''
        结果=[button(钮属性,
            span({'class':'linkedSessionLabel','data-dsh-css':样式模块},'关联会话'),
            权限画稿.引用({'kind':'session'}),
            具名图标.右chevron14({}),
        )]
        if 状态!='available':
            结果.append(p({
                'class':'detailNotice',
                'data-dsh-css':样式模块,
                'role':'status',
            },会话提示(状态)))
        return 结果

    def 绑页(自身,页签值:str)->可调用:
        '每一颗页签配一个只认自己值的回调'
        def 点击_页签(事件:object|None=None):
            '切换规则或记录'
            自身.属性['onTabChange'](页签值)
            自身.刷新()
        return 点击_页签

    def 绑打开会话(自身,任务:日程记录)->可调用:
        '打开原会话'
        def 打开(事件:object|None=None):
            自身.属性['onOpenSession'](任务.会话标识)
        return 打开

    def 改星期(自身,星期:tuple|list):
        '改每周的日子'
        自身.改显示(自身.显示.换星期(星期))

    def 选重复(自身,标识:str):
        '换成另一种重复。日期与时钟的选择面板跟着收起'
        自身.重复开=False
        自身.日期开=False
        自身.时间开=False
        表={'every-hour':'every','every-minute':'every','every-second':'every'}
        种类=表.get(标识,标识)
        显示=自身.显示.换种类(种类)
        if 种类=='every':
            显示=显示.换时刻(显示.时刻.换秒数('3600'))
        自身.改显示(显示)

    def 选日期(自身,日期:str):
        '月历写回 ISO 日期并收起'
        自身.日期开=False
        自身.改显示(自身.显示.换时刻(自身.显示.时刻.换日期(日期)))

    def 选时间(自身,时间:str):
        '时钟写回时刻并收起'
        自身.时间开=False
        自身.改显示(自身.显示.换时刻(自身.显示.时刻.换时刻(时间)))

    def 选时区(自身,时区:str):
        '换时区'
        自身.时区开=False
        自身.时区查询=''
        if 时区=='__empty':
            自身.刷新()
            return
        自身.改显示(自身.显示.换时刻(自身.显示.时刻.换时区(时区)))

    def 点击_更多按钮(自身,事件:object|None=None):
        '打开删除菜单'
        自身.菜单开=not 自身.菜单开
        自身.刷新()

    def 点击_日期按钮(自身,事件:object|None=None):
        '打开时落在草稿那天，再点一次收起'
        if not 自身.日期开:
            自身.日期视图=日期视图(自身.显示.时刻.日期)
        自身.日期开=not 自身.日期开
        自身.刷新()

    def 点击_时间按钮(自身,事件:object|None=None):
        '打开时光标落在草稿的时那一格，再点一次收起'
        if not 自身.时间开:
            自身.时钟光标=时钟光标(列=0,格=int(底时钟(自身.显示.时刻.时刻)[0:2]))
        自身.时间开=not 自身.时间开
        自身.刷新()

    def 改日期视图(自身,视图:日期点):
        '翻月只改本地视图'
        自身.日期视图=视图
        自身.刷新()

    def 改时钟光标(自身,光标:时钟光标):
        '换列或换格只改本地光标'
        自身.时钟光标=光标
        自身.刷新()

    def 点击_删除按钮(自身,标识:str):
        '打开删除确认'
        自身.菜单开=False
        自身.属性['onConfirm'](自身.属性['task'].标识)
        自身.刷新()

    def 关确认(自身):
        '关掉删除确认'
        自身.属性['onConfirm'](None)
        自身.刷新()

    def 确认删除(自身):
        '先留下这条，再等目录刷新确认删掉'
        自身.已确认删除=True
        自身.已通知删除=False
        自身.属性['onConfirm'](None)
        自身.属性['onDelete'](自身.属性['task'].标识)
        自身.刷新()

    def 取消(自身):
        '回到存下的值'
        自身.显示=自身.存下
        自身.失败=None
        自身.刷新()

    def 保存(自身):
        '本地检查过后提交。失败把中文留在提示里'
        #本地不合规则就停在失败句上，名字指令或时刻有改才写入请求
        显示=自身.显示
        无效=显示.错误()
        if 无效 is not None:
            自身.失败=无效
            自身.刷新()
            return
        任务=自身.属性['task']
        已存=自身.存下
        标题=None
        if 显示.标题.strip()!=已存.标题:
            标题=显示.标题.strip()
        正文=None
        if 显示.正文.strip()!=已存.正文:
            正文=显示.正文.strip()
        时刻=None
        if 显示.时刻键()!=已存.时刻键():
            时刻=显示.成变更()
        请求=保存请求(
            标识=任务.标识,期望更新于=任务.更新于,
            标题=标题,正文=正文,时刻=时刻,
        )
        #宿主抛错或带回失败码时，把中文留在失败上
        自身.待定=True
        自身.失败=None
        try:
            结果=自身.属性['onUpdateTiming'](请求)
        except Exception:
            自身.待定=False
            自身.失败='无法确认规则是否已更新。当前显示已保存的规则'
            自身.刷新()
            return
        自身.待定=False
        if not isinstance(结果,dict) or not 结果.get('ok'):
            自身.失败='无法确认规则是否已更新。当前显示已保存的规则'
        elif isinstance(结果.get('value'),dict) and 'code' in 结果['value']:
            自身.失败=时刻失败码.转页面文本(结果['value']['code'])
        else:
            值=结果.get('value')
            记录=值.get('record') if isinstance(值,dict) else None
            if 记录 is not None:
                新值=规则草稿.从记录(记录)
                自身.存下=新值
                自身.显示=新值
        自身.刷新()

    def 拆除(自身):
        '卸下相对时钟'
        if callable(自身.停时钟):
            自身.停时钟()
            自身.停时钟=None
        super().拆除()
