'create_personalized_page 的正文：整张卡片每轮算成一棵'
from __future__ import annotations
lazy from pywebbridge.元素 import (
    div,
    footer,
    header,
    label,
    p,
    span,
    strong,
    text,
    textarea,
)
lazy from ..ui_基础界面组件 import 按钮,按钮所有样式 as 按钮样式表
lazy from ..ui_基础界面组件 import 锚名工具
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 具名图标
lazy from .位置选择 import 位置选择
lazy from .卡片行为 import 卡片行为,下一编号
lazy from .样式_卡片 import 所有样式,样式模块

__all__=['页面卡片正文','状态句','阶段段','样式模块','所有样式','创建说明变了']

创建说明变了='creation-recommendations/changed'#说明收起存储换值后广播


class 状态句(p):
    '卡片里的一句状态。失败用 alert'
    def __init__(自身,文本:str,角色:str):
        super().__init__({'class':'status','data-dsh-css':样式模块,'role':角色},文本)


class 阶段段(span):
    '卡片头的阶段格。data-phase 留给样式按阶段上色'
    def __init__(自身,文本:str,阶段:str):
        super().__init__({
            'class':'phase',
            'data-dsh-css':样式模块,
            'role':'status',
            'data-phase':阶段,
        },文本)


class 页面卡片正文(卡片行为, 组件):
    '位置、进度、保留、撤销和恢复'
    __样式表__=(*所有样式,*按钮样式表)
    __监听事件__=(创建说明变了,)

    def __init__(自身,属性:object=None,**关键字参数:object):
        '只存本地状态。整棵在 渲染 里一次算完'
        合并=dict(属性) if isinstance(属性,dict) else {}
        合并.update(关键字参数)
        super().__init__(合并)
        自身.选中=None
        自身.自定义=None
        自身.信息=None
        自身.待定=None
        自身.错误=None
        自身.位置展开=False
        自身.信息标识=下一编号('creation-info')
        自身.自定义标识=下一编号('creation-custom')
        自身.位置锚名=锚名工具.新锚名('位置选择')

    def 子组件(自身)->tuple:
        '预填折叠体。展开状态归它自己，卡片每轮不重新造它'
        列=[]
        预填=自身.预填文()
        折叠类=自身.属性.get('Folded')
        if 预填 is not None and 折叠类 is not None:
            列.append(('预填',折叠类,{
                'text':预填,
                'expandLabel':'展开内容',
                'collapseLabel':'收起内容',
            }))
        return tuple(列)

    def 预填文(自身)->str|None:
        '提案里的预填原文。没有就不画这一段'
        详情=自身.当前详情()
        if not isinstance(详情,dict):
            return None
        初始=详情.get('initialContent')
        return 初始 if isinstance(初始,str) else None

    def 渲染(自身)->object:
        '标题头、消耗说明与正文。详情不合法时只留框架给的摘要'
        # 详情不合法时只留摘要
        摘要=自身.属性.get('summary')
        if 摘要 is None:
            摘要列=[]
        elif isinstance(摘要,(list,tuple)):
            摘要列=list(摘要)
        else:
            摘要列=[摘要]
        详情=自身.当前详情()
        if 详情 is None:
            return div({'data-dsh-css':样式模块},
                div({'class':'body','data-dsh-css':样式模块},*摘要列))
        数据=自身.当前数据()
        决定=自身.属性.get('decision') if isinstance(自身.属性.get('decision'),dict) else None
        阶段=None if 决定 is None else 决定.get('phase')
        处理中=自身.待定 is not None
        位置=自身.当前自定义()
        手写=自身.当前手写()
        可创建=自身.可创建()
        说明开=自身.当前说明开()
        # 标题头，说明开着时接上消耗说明
        根子=[header({'class':'header','data-dsh-css':样式模块},
            *自身.计算头(阶段,说明开))]
        if 说明开:
            根子.append(自身.计算说明(数据))
        # 应用结果、错误、创建或位置，以及取消和保留
        体子=list(摘要列)
        if 自身.预填文() is not None:
            体子.append(自身.计算预填())
        if isinstance(数据,dict) and 阶段!='failed':
            应用态=数据.get('application')
            if 应用态=='restart-required':
                体子.append(状态句('变更已保存，重启 DSH 后生效','status'))
            elif 应用态=='overridden':
                体子.append(状态句('其他配置覆盖了本次变更','status'))
            elif 应用态=='failed':
                体子.append(状态句('上一步更改未生效，请到插件页查看','status'))
            elif 应用态=='cancelled':
                体子.append(状态句('上一步更改已取消','status'))
        if 自身.错误 is not None:
            体子.append(状态句(自身.错误,'alert'))
        if 可创建:
            体子.append(自身.计算创建区(决定,处理中,位置,手写))
        else:
            体子.append(p({
                'class':'description',
                'data-dsh-css':样式模块,
            },'添加到 · '+自身.位置说明(数据)))
        if 阶段=='creating':
            体子.append(footer({'class':'footer','data-dsh-css':样式模块},
                按钮(
                    子节点='正在取消…' if 自身.待定=='cancel' else '取消创建',
                    变体='ghost',尺寸='sm',禁用=处理中,附加类='creationAction',
                    按下=自身.点击_动作按钮('cancel'),
                )))
        if 阶段 in ('installed','kept'):
            体子.append(自身.计算保留区(处理中,阶段))
        if 阶段=='removed':
            体子.append(footer({'class':'footer','data-dsh-css':样式模块},
                div({'class':'actions','data-dsh-css':样式模块},
                    按钮(
                        子节点='恢复中…' if 自身.待定=='restore' else '恢复',
                        变体='primary',尺寸='sm',禁用=处理中,附加类='creationAction',
                        按下=自身.点击_动作按钮('restore'),
                    ))))
        根子.append(div({'class':'body','data-dsh-css':样式模块},*体子))
        return div({'data-dsh-css':样式模块},*根子)

    def 位置说明(自身,数据:object)->str:
        '阶段说明里的位置名。已记录的自定义说明优先'
        位置文='右侧栏'
        if 自身.当前槽()=='page':
            位置文='会话 Tab'
        elif 自身.当前槽()=='sidebar-left':
            位置文='全局页面'
        if isinstance(数据,dict) and 数据.get('customLocation') is not None:
            位置文=str(数据['customLocation'])
        return 位置文

    def 计算说明(自身,数据:object)->object:
        '创建方式、token 消耗与撤销后源码去向'
        说明子=[
            p({},'用创造模式制作新页面，可随时移除'),
            p({},strong({},'创建可能耗时较长，并消耗大量 token')),
            p({},'点击「创建」后在后台运行，你可以继续聊天'),
        ]
        if isinstance(数据,dict) and 数据.get('bundleName') is not None:
            说明子.append(p({},'撤销后，源码仍保留在原工作区的 .pydsh-created-plugins/ 文件夹中'))
        return div({
            'id':自身.信息标识,
            'class':'info',
            'data-dsh-css':样式模块,
            'role':'note',
        },*说明子)

    def 计算头(自身,阶段:object,说明开:bool)->list:
        '标题、消耗说明的开关，以及当前阶段那句话'
        # 标题和消耗说明的开关
        信息文='创建方式与 token 消耗'
        信息按钮=按钮(
            图标=具名图标.警告16({'size':14}),
            变体='ghost',尺寸='sm',附加类='infoButton',
            无障碍名=信息文,
            额外属性={
                'aria-expanded':'true' if 说明开 else 'false',
                'aria-controls':自身.信息标识,
            },
            按下=自身.点击_信息按钮,
        )
        头子=[span({'class':'heading','data-dsh-css':样式模块},'个性化页面',信息按钮)]
        # 当前阶段那一句
        if 阶段=='dismissed':
            头子.append(阶段段('已忽略',阶段))
        elif 阶段=='replaced':
            头子.append(阶段段('已替换',阶段))
        elif 阶段=='creating':
            头子.append(阶段段('正在后台创建',阶段))
        elif 阶段=='installing':
            头子.append(阶段段('正在安装…',阶段))
        elif 阶段=='cancelled':
            头子.append(阶段段('已取消',阶段))
        elif 阶段=='installed':
            头子.append(阶段段('已安装',阶段))
        elif 阶段=='kept':
            头子.append(阶段段('已保留',阶段))
        elif 阶段=='removed':
            头子.append(阶段段('已移除',阶段))
        elif 阶段=='failed':
            头子.append(阶段段('创建失败，可重试',阶段))
        elif 阶段=='interrupted':
            头子.append(阶段段('创建中断，可重试',阶段))
        elif 阶段=='unconfirmed':
            头子.append(阶段段('结果待确认，请重试',阶段))
        return 头子

    def 计算预填(自身)->object:
        '预填内容的标题与折叠体。折叠体是子组件，自己的展开状态跨轮留住'
        子=[span({'class':'contentLabel','data-dsh-css':样式模块},'预填内容')]
        折叠坑=自身.取坑('预填')
        if 折叠坑 is not None:
            子.append(折叠坑)
        return div({'class':'content','data-dsh-css':样式模块},*子)

    def 计算创建区(自身,决定:dict|None,处理中:bool,位置:object,手写:str)->object:
        '位置选择、自定义说明与暂不需要加创建。决定缺席时是首次创建，否则是重试'
        # 位置选择，自定义时再加说明框
        控件子=[div({'class':'locationRow','data-dsh-css':样式模块},
            span({'class':'locationLabel','data-dsh-css':样式模块},'添加到'),
            位置选择(位置,处理中,自身.位置展开,自身.位置锚名,自身.点击_位置锚,自身.设选中),
        )]
        if 位置=='custom':
            输入属性={
                'id':自身.自定义标识,
                'rows':2,
                'maxlength':1000,
                'placeholder':'例如：在左侧加一个入口，打开全屏日历',
                '输入中时':自身.改自定义,
            }
            if 处理中:
                输入属性['disabled']=True
            控件子.append(div({'class':'customLocation','data-dsh-css':样式模块},
                label({
                    'class':'locationLabel',
                    'data-dsh-css':样式模块,
                    'for':自身.自定义标识,
                },'你希望放在哪里？'),
                textarea(输入属性,text(手写)),
            ))
        # 暂不需要，以及首次创建或重试
        if 自身.待定=='create':
            创建文='开始创建…'
        elif 决定 is None:
            创建文='创建'
        else:
            创建文='重新创建'
        控件子.append(footer({'class':'footer','data-dsh-css':样式模块},
            div({'class':'actions','data-dsh-css':样式模块},
                按钮(
                    子节点='暂不需要',
                    变体='ghost',尺寸='sm',禁用=处理中,附加类='creationAction',
                    按下=自身.点击_动作按钮('dismiss'),
                ),
                按钮(
                    子节点=创建文,
                    变体='primary',尺寸='sm',附加类='creationAction',
                    禁用=处理中 or (位置=='custom' and 手写.strip()==''),
                    按下=自身.点击_动作按钮('create'),
                ),
            )))
        return div({'class':'controls','data-dsh-css':样式模块},*控件子)

    def 计算保留区(自身,处理中:bool,阶段:object)->object:
        '已安装或已保留时的撤销，以及尚未保留时的保留'
        动作子=[按钮(
            子节点='撤销',
            变体='ghost',尺寸='sm',禁用=处理中,附加类='creationAction',
            按下=自身.点击_动作按钮('undo'),
        )]
        if 阶段!='kept':
            动作子.append(按钮(
                子节点='保留',
                变体='primary',尺寸='sm',禁用=处理中,附加类='creationAction',
                按下=自身.点击_动作按钮('keep'),
            ))
        return footer({'class':'footer','data-dsh-css':样式模块},
            span({'class':'scope','data-dsh-css':样式模块},'可随时移除'),
            div({'class':'actions','data-dsh-css':样式模块},*动作子),
        )
