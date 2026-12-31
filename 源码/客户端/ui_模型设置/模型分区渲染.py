'模型分区页的渲染块：行、装卡、添加区与编辑卡份额'
from __future__ import annotations
lazy from dataclasses import replace
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from .模型设置规格 import 模型分区规格
    from .存储 import 提供方行规格,命名空间视图
lazy from pywebbridge.元素 import button,div,h2,li,option,p,section,select,span,ul
lazy from ..ui_基础界面组件 import 图标
lazy from .存储 import 就绪阶段,失败阶段
lazy from .模型设置规格 import 编辑目标
lazy from .编辑器页脚 import 样式模块

__all__=[
    '模型分区渲染','模型分区节','模型行项','装卡项',
    '添加区','分段控件','删除确认层',
]

class 模型分区渲染:
    '模型分区页的渲染块。靠混入拼进 模型分区，状态都在那个实例上'

    def 渲染(自身)->object:
        '整页那一节。删除确认由节自己接在最后'
        return 模型分区节(自身)

    def 取槽节点(自身,槽名:str,拥有方:dict|None=None,选项:dict|None=None)->object:
        '取一次业主槽。没有 renderSlot 或槽是空的，就没有节点'
        槽=自身.属性.get('renderSlot')
        if callable(槽) is not True:
            return None
        return 槽(槽名,{} if 拥有方 is None else 拥有方,选项)

    def 已保存说明(自身,规格:模型分区规格)->编辑目标|None:
        '已保存的目标要在最新行里重新取显示名'
        目标=自身.已保存
        if 目标 is None:
            return None
        行=规格.找行(目标.提供方)
        if 行 is None:
            return 目标
        return replace(目标,显示名=行.条目.显示名)

    def 计算行种类(自身,规格:模型分区规格,行节点:提供方行规格)->str|None:
        '这一行画成装卡还是普通行。命名空间取不到时这一行不画'
        目标=编辑目标.从行(行节点)
        if 规格.命名空间(目标.设置命名空间) == None:
            return None
        if 自身.需要装(规格,行节点) is True:
            if 行节点.条目.提供方 not in 自身.已关装卡:
                return '装'
        return '行'

    def 需要装(自身,规格:模型分区规格,行节点:提供方行规格)->bool:
        '没有可用提供方时，首张卡只让人填密钥'
        if 规格.任一可用 is True:
            return False
        if 行节点.条目.提供方=='deepseek-account':
            return False
        if len(行节点.条目.设置路径)>0:
            return False
        if 行节点.凭据 is not None and 行节点.凭据.已配置 is True:
            return False
        return True

    def 取卡槽(自身,提供方行:提供方行规格)->object:
        '按路由取这一行已经画好的槽位节点'
        return 自身.取槽节点(
            'settings.models.provider-card',
            {
                'provider':自身.条目对外(提供方行.条目),
                'configured':提供方行.已配置,
                'keyConfigured':提供方行.密钥已配(),
            },
            {'entryKey':提供方行.条目.设置命名空间},
        )

    def 计算装属性(自身,提供方行:提供方行规格,目标:编辑目标,命名空间:命名空间视图)->dict:
        '首张装卡的份额'
        属性=自身.计算编辑器属性(提供方行,目标,命名空间)
        属性['onClose']=自身.计算关装卡回调(目标)
        return 属性

    def 计算编辑器属性(自身,提供方行:提供方行规格,目标:编辑目标,命名空间:命名空间视图)->dict:
        '一张提供方编辑器的份额'
        规格=自身.规格
        return {
            'provider':目标.提供方,
            'displayName':目标.显示名,
            'settingsPath':目标.设置路径,
            'namespace':命名空间,
            'schema':规格.模式,
            'operations':规格.操作,
            'readOnly':规格.可写 is not True,
            'credential':提供方行.凭据,
            'credentialChecks':提供方行.凭据检查,
            'defaultBaseURL':目标.默认基址,
            'baseURLEnv':目标.基址环境,
            'nativeAuth':目标.原生认证,
            'declared':True if 目标.声明 is True else None,
            'onClose':自身.计算关编辑回调(目标),
            'onBusyChange':自身.目录忙变,
        }

    def 计算目录属性(自身,提供方行:提供方行规格,目标:编辑目标,命名空间:命名空间视图)->dict:
        '添加卡里目录编辑器的份额'
        属性=自身.计算编辑器属性(提供方行,目标,命名空间)
        属性['hideTitle']=True
        if 提供方行.凭据检查 != None:
            属性['credentialChecks']=提供方行.凭据检查
        return 属性

    def 计算自定义属性(自身)->dict:
        '自定义提供方卡的份额'
        已占=[]
        for 行 in 自身.规格.行列表:
            已占.append(行.条目.提供方)
        修订=None
        派=自身.规格.命名空间('llm-pi-ai')
        if 派 != None:
            修订=派.修订
        return {
            'taken':已占,
            'protocols':自身.规格.协议,
            'reasoningLevels':自身.规格.推理档位,
            'revision':修订,
            'operations':自身.规格.操作,
            'readOnly':自身.规格.可写 is not True,
            'onClose':自身.关自定义,
            'onBusyChange':自身.自定义忙变,
        }


class 模型分区节(section):
    '整页那一节。删除确认有目标时接在最后'

    def __init__(自身,页面:object):
        规格=页面.重读规格()
        内容=[]
        if isinstance(规格.阶段,失败阶段):
            #加载失败：只留一句错误与重试钮
            文='' if 规格.阶段.错误 is None else str(规格.阶段.错误)
            内容.append(p({'class':'error','data-dsh-css':样式模块},
                '加载提供商目录失败: '+文))
            内容.append(button({
                'type':'button',
                'class':'secondaryButton',
                'data-dsh-css':样式模块,
                '被点击时':页面.点击_重试按钮,
            },'重试'))
        elif 页面.曾就绪 is not True:
            #首轮还没就绪：只有标题与引导语
            内容.append(h2({'class':'title','data-dsh-css':样式模块},'模型'))
            内容.append(p({'class':'intro','data-dsh-css':样式模块},
                '填入各提供商的 API 密钥即可使用其模型。'))
        else:
            #就绪：标题、只读提示、已保存提示、行表、添加区与页脚
            内容.append(h2({'class':'title','data-dsh-css':样式模块},'模型'))
            内容.append(p({'class':'intro','data-dsh-css':样式模块},
                '填入各提供商的 API 密钥即可使用其模型。'))
            if 规格.可写 is not True and isinstance(规格.阶段,就绪阶段):
                内容.append(p({'class':'notice','data-dsh-css':样式模块},
                    '当前部署的设置文档为只读。'))
            已存=页面.已保存说明(规格)
            if 已存 != None:
                内容.append(p(
                    {'class':'savedNotice','data-dsh-css':样式模块,
                     'role':'status','aria-live':'polite'},
                    已存.套说明('已保存 {provider}。'),
                ))
            项节点=[]
            for 行 in 规格.已配置:
                种类=页面.计算行种类(规格,行)
                if 种类=='装':
                    项节点.append(装卡项(页面,行))
                elif 种类=='行':
                    项节点.append(模型行项(页面,规格,行))
            内容.append(ul({'class':'rows','data-dsh-css':样式模块},*项节点))
            内容.append(添加区(页面,规格))
            页脚=页面.取槽节点('settings.models.footer')
            if 页脚 != None:
                内容.append(页脚)
        目标=页面.删除目标
        if 目标 is not None:
            内容.append(删除确认层(页面,目标))
        super().__init__({'class':'section','data-dsh-css':样式模块},*内容)


class 模型行项(li):
    '一行提供方：身份、动作、槽位与按需打开的编辑器'

    def __init__(自身,页面:object,规格:模型分区规格,行节点:提供方行规格):
        目标=编辑目标.从行(行节点)
        开着=页面.添加开 is not True and 页面.编辑中 != None
        开着=开着 and 页面.编辑中.提供方==目标.提供方
        #身份：显示名、自定义标、登录态或密钥状态点
        身份子=[span(
            {'class':'rowName','data-dsh-css':样式模块},
            行节点.条目.显示名,
        )]
        if 行节点.条目.声明 is True:
            身份子.append(span(
                {'class':'rowTag','data-dsh-css':样式模块},'自定义'))
        if 行节点.条目.提供方=='deepseek-account':
            身份子.append(span(
                {'class':'accountStatus','data-dsh-css':样式模块},
                span({
                    'class':'credentialDot credentialDotConfigured',
                    'data-dsh-css':样式模块,
                    'aria-hidden':'true',
                }),
                '已登录',
            ))
        elif 行节点.密钥已配() is True:
            身份子.append(span({
                'class':'credentialDot credentialDotConfigured',
                'data-dsh-css':样式模块,
                'role':'img',
                'aria-label':'API 密钥已配置',
                'title':'API 密钥已配置',
            }))
        elif 行节点.密钥引用 != None:
            if 行节点.凭据 is not None and 行节点.凭据.已配置 is False:
                身份子.append(span({
                    'class':'credentialDot credentialDotMissing',
                    'data-dsh-css':样式模块,
                    'role':'img',
                    'aria-label':'API 密钥缺失',
                    'title':'API 密钥缺失',
                }))
        #动作：编辑与删除，状态不足时禁用
        动作子=[]
        就绪=isinstance(规格.阶段,就绪阶段)
        if 行节点.条目.提供方!='deepseek-account':
            编属性={
                'type':'button',
                'class':'secondaryButton',
                'data-dsh-css':样式模块,
                'aria-label':目标.套说明('编辑 {provider}'),
                '被点击时':页面.计算点编辑回调(目标,开着),
            }
            if 开着 is not True and 就绪 is not True:
                编属性['disabled']=True
            动作子.append(button(编属性,'编辑'))
        if 行节点.可移除 is True:
            删属性={
                'type':'button',
                'class':'dangerButton',
                'data-dsh-css':样式模块,
                'aria-label':目标.套说明('删除 {provider}'),
                '被点击时':页面.计算点删除回调(目标),
            }
            if 规格.可写 is not True or 就绪 is not True:
                删属性['disabled']=True
            动作子.append(button(删属性,'删除'))
        项子=[div(
            {'class':'rowHead','data-dsh-css':样式模块},
            span({'class':'rowIdentity','data-dsh-css':样式模块},*身份子),
            span({'class':'rowActions','data-dsh-css':样式模块},*动作子),
        )]
        if 行节点.条目.错误 != None:
            项子.append(p(
                {'class':'error','data-dsh-css':样式模块,'role':'alert'},
                str(行节点.条目.错误),
            ))
        槽节点=页面.取卡槽(行节点)
        if 槽节点 != None:
            项子.append(槽节点)
        if 开着 is True:
            编辑=页面.取坑('编辑卡')
            if 编辑 != None:
                项子.append(编辑)
        super().__init__({'class':'rowCard','data-dsh-css':样式模块},*项子)


class 装卡项(li):
    '首张装卡：错误、编辑器与槽位'

    def __init__(自身,页面:object,行节点:提供方行规格):
        项子=[]
        if 行节点.条目.错误 != None:
            项子.append(p(
                {'class':'error','data-dsh-css':样式模块,'role':'alert'},
                str(行节点.条目.错误),
            ))
        编辑=页面.取坑('装-'+行节点.条目.提供方)
        if 编辑 != None:
            项子.append(编辑)
        槽节点=页面.取卡槽(行节点)
        if 槽节点 != None:
            项子.append(槽节点)
        super().__init__({'class':'setupCard','data-dsh-css':样式模块},*项子)


class 添加区(div):
    '添加按钮，或已经展开的添加卡'

    def __init__(自身,页面:object,规格:模型分区规格):
        子=[]
        就绪=isinstance(规格.阶段,就绪阶段)
        if 页面.添加开 is not True:
            if 规格.目录提供 is True or 规格.自定义提供 is True:
                #收起时只有一颗添加钮，没有入口可开时连钮都不画
                钮属性={
                    'type':'button',
                    'class':'addButton',
                    'data-dsh-css':样式模块,
                    '被点击时':页面.点击_添加按钮,
                }
                if 规格.可写 is not True or 就绪 is not True:
                    钮属性['disabled']=True
                elif 规格.可添加==() and 规格.协议==():
                    钮属性['disabled']=True
                钮子=[]
                加图=图标('plus-16',{'size':14})
                if 加图 is not None:
                    钮子.append(加图)
                钮子.append('添加模型提供商')
                子.append(div({'class':'addActions','data-dsh-css':样式模块},
                    button(钮属性,*钮子)))
        else:
            #展开：页签或标题加说明，再是两个按需挂载的面板
            两种=规格.目录提供 and 规格.自定义提供
            方式=页面.添加方式
            if 两种 is not True:
                if 规格.自定义提供 is True:
                    方式='custom'
                else:
                    方式='catalog'
            卡子=[]
            式子=[]
            if 两种 is True:
                式子.append(分段控件(页面))
            else:
                标题='自定义模型 API'
                if 方式=='catalog':
                    标题='第三方模型提供商'
                式子.append(div(
                    {'class':'editorHeader','data-dsh-css':样式模块},
                    span({'class':'editorTitle','data-dsh-css':样式模块},标题),
                ))
            说明='连接中转站、自部署服务或其他兼容 OpenAI / Anthropic 协议的接口，需填写 API 地址、协议和模型。'
            if 方式=='catalog':
                说明='从内置目录中选择 OpenAI、Anthropic、Kimi 等提供商，填入其 API 密钥即可使用。'
            式子.append(p({'class':'advancedHint','data-dsh-css':样式模块},说明))
            卡子.append(div({'class':'addModes','data-dsh-css':样式模块},
                *式子))
            目录挂=方式=='catalog' or 'catalog' in 页面.已访问
            草稿=页面.草稿目标(规格)
            if 目录挂 is True and 草稿 != None:
                面属性={
                    'class':'addPanel',
                    'data-dsh-css':样式模块,
                    'id':页面.添加编号+'-catalog-panel',
                }
                if 两种 is True:
                    面属性['role']='tabpanel'
                    面属性['aria-labelledby']=页面.添加编号+'-catalog'
                if 方式!='catalog':
                    面属性['hidden']=True
                面子=[]
                项列=[]
                for 候选 in 规格.可添加:
                    项列.append(option(
                        {'value':候选.提供方行.条目.提供方},
                        候选.提供方行.条目.显示名,
                    ))
                选属性={
                    'class':'input selectInput',
                    'data-dsh-css':样式模块,
                    'value':草稿.提供方,
                    'aria-label':'提供商',
                    'disabled':页面.目录忙,
                    '已变更时':页面.改选,
                }
                面子.append(div(
                    {'class':'field','data-dsh-css':样式模块},
                    span({'class':'fieldLabel','data-dsh-css':样式模块},
                        '提供商'),
                    select(选属性,*项列),
                ))
                编辑=页面.取坑('编辑卡')
                if 编辑 != None:
                    面子.append(编辑)
                添加行=规格.找行(草稿.提供方)
                if 添加行 != None:
                    槽节点=页面.取卡槽(添加行)
                    if 槽节点 != None:
                        面子.append(槽节点)
                卡子.append(div(面属性,*面子))
            自定义挂=方式=='custom' or 'custom' in 页面.已访问
            if 自定义挂 is True and 规格.自定义提供 is True:
                面属性={
                    'class':'addPanel',
                    'data-dsh-css':样式模块,
                    'id':页面.添加编号+'-custom-panel',
                }
                if 两种 is True:
                    面属性['role']='tabpanel'
                    面属性['aria-labelledby']=页面.添加编号+'-custom'
                if 方式!='custom':
                    面属性['hidden']=True
                面子=[]
                自定义=页面.取坑('自定义卡')
                if 自定义 != None:
                    面子.append(自定义)
                卡子.append(div(面属性,*面子))
            子.append(div({'class':'addCard','data-dsh-css':样式模块},*卡子))
        super().__init__({'class':'addBlock','data-dsh-css':样式模块},*子)


class 分段控件(div):
    '两种添加方式的页签。页签按这一轮的添加方式标选中'

    def __init__(自身,页面:object):
        选项列=[
            ('catalog','第三方模型提供商',len(页面.规格.可添加)==0,
                '目录中的提供商都已添加。'),
            ('custom','自定义模型 API',len(页面.规格.协议)==0,
                '没有可用的 API 协议。'),
        ]
        页签=[]
        for 取值,标签,禁用,题 in 选项列:
            属性={
                'type':'button',
                'class':'tab',
                'data-dsh-css':样式模块,
                'role':'tab',
                'id':页面.添加编号+'-'+取值,
                'aria-selected':'true' if 页面.添加方式==取值 else 'false',
                'aria-controls':页面.添加编号+'-'+取值+'-panel',
                '被点击时':页面.计算切添加方式回调(取值),
            }
            if 禁用 is True:
                属性['disabled']=True
                属性['title']=题
            elif 页面.目录忙 or 页面.自定义忙:
                属性['disabled']=True
            页签.append(button(属性,标签))
        super().__init__({
            'class':'segmented',
            'data-dsh-css':样式模块,
            'role':'tablist',
            'aria-label':'添加方式',
        },*页签)


class 删除确认层(div):
    '删除确认这一层。目标由调用方判断，这里只画有目标的那一份'

    def __init__(自身,页面:object,目标:编辑目标):
        标题=目标.套说明('删除 {provider}？')
        说明=目标.套说明(
            '删除 {provider} 会移除其配置；其使用的凭证（如有）由其他位置管理，将会保留。')
        #点了名密钥引用时，说明改成会一并删掉存下的密钥
        if 目标.凭据引用 != None:
            说明=目标.套说明(
                '删除 {provider} 会移除其配置和存储的 API 密钥。')
        取消属性={
            'type':'button',
            'class':'secondaryButton',
            'data-dsh-css':样式模块,
            '被点击时':页面.关删除,
        }
        if 页面.删除中 is True:
            取消属性['disabled']=True
        确认文='删除 '+目标.显示名
        if 页面.删除中 is True:
            确认文='正在删除 '+目标.显示名+'…'
        确定属性={
            'type':'button',
            'class':'secondaryButton deleteConfirm',
            'data-dsh-css':样式模块,
            '被点击时':页面.确认删除,
        }
        if 页面.删除中 is True:
            确定属性['disabled']=True
        脚=[button(取消属性,'取消'),button(确定属性,确认文)]
        if 页面.删除失败 is not None:
            脚.insert(0,p({'class':'error','data-dsh-css':样式模块},
                页面.删除失败))
        super().__init__({'class':'root','data-dsh-css':'modal'},
            div({'class':'mask','data-dsh-css':'modal','aria-hidden':'true'}),
            div({
                'class':'dialog deleteDialog',
                'data-dsh-css':'modal',
                'role':'dialog',
                'aria-modal':'true',
                'tabindex':'-1',
                'aria-label':标题,
            },
                div({'class':'content','data-dsh-css':'modal'},
                    div({'class':'header','data-dsh-css':'modal'},
                        div({'class':'title','data-dsh-css':'modal'},标题),
                        button({
                            'type':'button',
                            'class':'close',
                            'data-dsh-css':'modal',
                            'data-modal-autofocus':'',
                            '被点击时':页面.关删除,
                        },'关闭'),
                    ),
                    div({'class':'description','data-dsh-css':'modal'},
                        说明),
                    div({'class':'footer','data-dsh-css':'modal'},*脚),
                ),
            ),
        )
