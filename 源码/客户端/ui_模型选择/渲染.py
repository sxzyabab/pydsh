'模型选择座位的渲染：菜单表面补充样式、图标字形与菜单内容的构造'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,div,input,section,span
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素
lazy from ..样式工具 import 元素造件工具
lazy from ..ui_基础界面组件 import (
    描边图标工具,
    常规描边,
    描边图标集,
)
lazy from ..ui_基础界面组件 import 菜单组样式表 as 菜单组样式,菜单组样式模块
lazy from ..ui_基础界面组件 import 状态点标记
lazy from ..ui_基础界面组件 import 状态点所有样式 as 状态点样式
lazy from ..ui_基础界面组件 import 菜单表面样式模块
lazy from .样式_模型选择 import 样式模块,所有样式 as 模型选择样式
if 仅类型检查:
    from .座位 import 模型选择
    from .规格 import (
        力度选项规格,
        目录规格,
        派生规格,
        提供方规格,
        模型规格,
    )

__all__=[
    '渲染工具',
    '触发按钮','菜单层','状态句','空态句','模型分组列',
    '根格格子','搜索行','清除按钮','错误行','警示行',
    '分组节','模型选项按钮','力度选项按钮',
    '元素造件工具',
    '菜单表面前缀','菜单表面样式文本','菜单表面补充样式','所有样式',
]

################################ 菜单表面补充 ################################

菜单表面前缀='[data-dsh-css="'+菜单表面样式模块+'"]'
菜单表面样式文本=f'''
{菜单表面前缀}.surface.model-menu{{ {样式({
    '定位':'absolute','上':f'calc(100% + 4{像素})','右':0,
    '层叠顺序':1100,
    '显示':'flex','弹性方向':'column',
    '宽度':'max-content',
    '最小宽度':'min(240px, calc(100vw - 32px))',
    '最大宽度':'min(420px, calc(100vw - 32px))',
    '最大高度':'min(360px, calc(100vh - 96px))',
    '溢出':'hidden','内边距':f'4{像素}','边框':0,
    变量('dsw-elevation-stroke-color'):变量('dsw-alias-border-l1'),
    '盒阴影':变量('dsw-elevation-prominent'),
    '颜色':变量('dsw-alias-label-primary'),
    变量('dsh-scrollbar-thumb'):变量('dsw-alias-scrollbar-bg-l2'),
    变量('dsh-scrollbar-thumb-hover'):变量('dsw-alias-scrollbar-hover-l2'),
})} }}
'''
菜单表面补充样式=[{
    '样式类型':'css字符串',
    '内容':菜单表面样式文本,
    'ID':'模型选择菜单表面样式',
}]
所有样式=[*模型选择样式,*菜单组样式,*状态点样式,*菜单表面补充样式]


class 渲染工具:
    '命令与菜单共用的两个字形'

    @staticmethod
    def 数据图标(属性:dict|None=None)->object:
        '常规数据字形。命令和触发器各用一次'
        图=描边图标工具.描边图标(属性,'0 0 16 16',[
            {'d':'M7.8667 0.349609C8.96906 0.349634 10.0601 0.481272 11.0317 0.735352C11.9973 0.987845 12.8453 1.362 13.4644 1.84766C14.0744 2.32629 14.507 2.95539 14.5161 3.69336H14.5171V8.53516C14.0843 8.32076 13.6108 8.17679 13.1108 8.11816C13.1831 7.96848 13.2162 7.82856 13.2163 7.70312V5.76758C12.6269 6.16618 11.8739 6.47995 11.0317 6.7002C10.0602 6.95423 8.96896 7.08494 7.8667 7.08496C6.76461 7.08493 5.67411 6.95415 4.70264 6.7002C3.85994 6.48006 3.10694 6.1662 2.51709 5.76758V7.70312L2.521 7.78418C2.56374 8.19554 2.93361 8.74414 3.91357 9.23145C4.9281 9.73585 6.35004 10.0371 7.8667 10.0371C8.26373 10.0371 8.6543 10.0141 9.03271 9.97461C8.75596 10.3799 8.54664 10.8349 8.42041 11.3232C8.23666 11.3313 8.0518 11.3369 7.8667 11.3369C6.20108 11.3369 4.57025 11.01 3.33447 10.3955C3.04163 10.2499 2.76658 10.0836 2.51709 9.90039V11.6738C2.51728 12.1379 2.88589 12.7556 3.92236 13.292C4.93457 13.8157 6.35342 14.1289 7.8667 14.1289C8.12318 14.1289 8.37694 14.1161 8.62646 14.0986C8.82021 14.5535 9.08999 14.9682 9.41943 15.3271C8.91285 15.3934 8.39149 15.4287 7.8667 15.4287C6.19761 15.4287 4.56379 15.0869 3.32568 14.4463C2.11244 13.8185 1.21649 12.8562 1.21631 11.6738V3.76367C1.21595 3.74853 1.21438 3.733 1.21436 3.71777C1.21436 2.96917 1.65103 2.33053 2.26807 1.84668C2.88747 1.36112 3.73675 0.987685 4.70264 0.735352C5.67413 0.481376 6.76457 0.349636 7.8667 0.349609Z','fill':'currentColor'},
            {'d':'M12.8936 10.0361L13.2061 10.5566C13.2296 10.5959 13.2651 10.6562 13.3027 10.707C13.3469 10.7666 13.4148 10.8431 13.5195 10.9023C13.6244 10.9617 13.725 10.9801 13.7988 10.9873C13.8619 10.9934 13.9318 10.9932 13.9775 10.9932H14.6162L14.8896 11.4502L14.5947 11.9443C14.5698 11.9859 14.5312 12.0483 14.5029 12.1084C14.4781 12.1611 14.4514 12.2312 14.4395 12.3164L14.4326 12.4072L14.4395 12.4971C14.4514 12.5825 14.4781 12.6532 14.5029 12.7061C14.5312 12.7661 14.5689 12.8287 14.5938 12.8701L14.8896 13.3633L14.6162 13.8213H13.9775C13.9318 13.8213 13.8619 13.821 13.7988 13.8271C13.7433 13.8326 13.6728 13.8442 13.5967 13.875L13.5195 13.9121C13.4148 13.9714 13.3469 14.0478 13.3027 14.1074C13.265 14.1583 13.2296 14.2186 13.2061 14.2578L12.8936 14.7783H12.3115L11.999 14.2578C11.9755 14.2186 11.9401 14.1583 11.9023 14.1074C11.8693 14.0628 11.823 14.0083 11.7578 13.959L11.6855 13.9121L11.6074 13.875C11.5316 13.8445 11.4615 13.8325 11.4062 13.8271C11.3432 13.821 11.2733 13.8213 11.2275 13.8213H10.5889L10.3135 13.3633L10.6104 12.8701C10.6352 12.8287 10.6739 12.7661 10.7021 12.7061C10.7352 12.6357 10.7724 12.534 10.7725 12.4072C10.7724 12.2804 10.7352 12.1788 10.7021 12.1084C10.6739 12.0483 10.6353 11.9859 10.6104 11.9443L10.3135 11.4502L10.5889 10.9932H11.2275C11.2733 10.9932 11.3432 10.9934 11.4062 10.9873C11.4801 10.9801 11.5808 10.9616 11.6855 10.9023C11.7903 10.843 11.8582 10.7666 11.9023 10.707C11.94 10.6562 11.9755 10.5959 11.999 10.5566L12.3115 10.0361H12.8936Z','stroke':'currentColor'},
        ],16,常规描边)
        图.子节点[1].属性['stroke-miterlimit']='10'
        return 图

    @staticmethod
    def 右箭头图标(属性:dict|None=None)->object:
        '常规一像素右箭头'
        return 描边图标工具.描边图标(属性,'0 0 16 16',[
            'M6 12L9.29289 8.70711C9.68342 8.31658 9.68342 7.68342 9.29289 7.29289L6 4',
        ],14,常规描边)

    @staticmethod
    def 指标段(模型:模型规格)->str|None:
        '模型行下方的智力与价位档文字。两项都没有时返回 None，调用方不画这一行'
        段=[]
        if 模型.智力 is not None:
            段.append('智力 '+模型.智力)
        if 模型.价位 is not None:
            段.append('价位 '+模型.价位)
        if len(段)==0:
            return None
        return ' · '.join(段)


################################ 触发钮 ################################

class 触发按钮(button):
    '座位上的触发器。属性和子节点全部由这一轮状态算出'
    def __init__(自身,座位:模型选择,派生:派生规格):
        '触发器。属性全部由这一轮状态算出'
        属性={
            'class':'trigger',
            'data-dsh-css':样式模块,
            'type':'button',
            '被点击时':座位.点击_触发按钮,
            'aria-label':派生.触发读法,
            'aria-haspopup':'menu',
            'aria-expanded':'true' if 座位.打开 else 'false',
            'aria-busy':'true' if 派生.是否忙碌 else 'false',
            'title':派生.触发文,
            'data-selection-focus':'' if 座位.选定焦点 else None,
        }
        if 座位.份额.锁定:
            属性['disabled']=True
        图=渲染工具.数据图标({'class':'triggerIcon','size':16})
        图.属性['data-dsh-css']=样式模块
        子=[
            图,
            span(
                {'class':'triggerLabel','data-dsh-css':样式模块},
                派生.模型文,
            ),
        ]
        if 派生.力度文 != None:
            子.append(span(
                {'class':'triggerEffort','data-dsh-css':样式模块},
                派生.力度文,
            ))
        if 派生.是否忙碌:
            子.append(状态点标记(状态='ongoing'))
        else:
            if 座位.打开:
                类名='chevron chevronOpen'
            else:
                类名='chevron'
            箭=描边图标集.下箭头({'class':类名})
            箭.属性['data-dsh-css']=样式模块
            子.append(箭)
        super().__init__(属性,*子)


################################ 菜单层 ################################

class 菜单层(div):
    '菜单材质与这一轮的条目。材质层与背板跟菜单表面组件同形，位置由 model-menu 规则管'
    def __init__(自身,座位:模型选择,状态:目录规格,派生:派生规格):
        '菜单材质与这一轮的条目。位置由 model-menu 规则管'
        材质={'class':'surface model-menu','data-dsh-css':菜单表面样式模块}
        材质['data-menu-material']='translucent'
        材质['data-anchor-side']='top'
        材质['data-anchor-align']='end'
        if 座位.面板=='model':
            材质['role']='group'
        else:
            材质['role']='menu'
        #行可点与画出来的菜单行同序，键盘换高亮靠它数行数
        座位.行可点=[]
        子=[]
        if 座位.面板=='root':
            #根面板两格：模型与推理等级
            子.append(根格格子(座位,'模型',派生.模型文,座位.钻模型))
            座位.行可点.append(True)
            if 派生.推理 != None:
                if 派生.力度文 == None:
                    力度文=''
                else:
                    力度文=派生.力度文
                子.append(根格格子(座位,'推理等级',力度文,座位.钻力度))
                座位.行可点.append(True)
        elif 座位.面板=='model':
            #模型面板：搜索、状态句、失败行、分组列与空态
            if 派生.显示搜索:
                子.append(搜索行(座位,派生,派生.是否忙碌))
            if 状态.状态=='loading':
                子.append(状态句('正在刷新模型列表…'))
            if 状态.错误 != None:
                子.append(错误行(座位,状态.错误,'重试',座位.点击_重试按钮))
            for 失败 in 状态.失败:
                子.append(警示行(座位,失败.显示名(),失败.消息,
                    座位.点击_重试按钮))
            子.append(模型分组列(座位,状态,派生))
            if 状态.状态=='ready' and len(派生.过滤)==0:
                if len(派生.候选列)==0:
                    子.append(空态句('暂无可用模型',True))
                else:
                    子.append(空态句('没有匹配的模型。',True))
        elif 座位.面板=='effort':
            #推理等级面板：错误行，然后是空态或逐档选项
            if 状态.错误 != None:
                子.append(错误行(座位,状态.错误,'重新加载',座位.点击_重试按钮))
            if len(派生.力度选项)==0:
                子.append(空态句('当前模型未提供推理等级。'))
            else:
                下标=0
                for 级 in 派生.力度选项:
                    选项=力度选项按钮(座位,级,下标,状态,派生)
                    子.append(选项)
                    座位.行可点.append(选项.可点)
                    下标+=1
        super().__init__(材质,
            div({'aria-hidden':'true','class':'material',
                'data-dsh-css':菜单表面样式模块}),
            *子,
            div({'aria-hidden':'true','class':'backing',
                'data-dsh-css':菜单表面样式模块}),
        )


################################ 菜单条目 ################################

class 状态句(div):
    '一句进度状态'
    def __init__(自身,文本:str):
        '文字放进状态类容器'
        super().__init__({'class':'status','data-dsh-css':样式模块},文本)


class 空态句(div):
    '一句空态。带角色时读屏会把它当状态播报'
    def __init__(自身,文本:str,播报:bool=False):
        '播报为真时补上 status 角色'
        属性={'class':'empty','data-dsh-css':样式模块}
        if 播报 is True:
            属性['role']='status'
        super().__init__(属性,文本)


class 模型分组列(div):
    '每个提供方一节的模型分组列。顺带把每一行可点记进座位'
    def __init__(自身,座位:模型选择,状态:目录规格,派生:派生规格):
        '每个提供方一节的模型分组列，顺带记下每一行可否点'
        组描述=[]
        模型序=0
        组序=0
        for 提供方组 in 派生.过滤:
            按钮列=[]
            for 模型 in 提供方组.模型列:
                选项=模型选项按钮(座位,提供方组,模型,模型序,状态,派生)
                按钮列.append(选项)
                座位.行可点.append(选项.可点)
                模型序+=1
            组描述.append(分组节(座位,组序,提供方组.显示名(),按钮列))
            组序+=1
        if 状态.状态=='loading' or 派生.是否忙碌:
            忙文='true'
        else:
            忙文='false'
        属性={
            'class':元素造件工具.拼类('groups','scrollable'),
            'data-dsh-css':样式模块,
            'id':座位.标识+'-models',
            'role':'menu',
            'aria-label':'模型',
            'aria-busy':忙文,
        }
        if len(派生.过滤)==0:
            属性['hidden']=True
        super().__init__(属性,*组描述)


class 根格格子(button):
    '根菜单的一格，点了钻进下一层'
    def __init__(自身,座位:模型选择,标签:str,取值:str,点击回调:可调用):
        '根菜单的一格，带右箭头与点击回调'
        箭=渲染工具.右箭头图标({'class':'cellChevron'})
        箭.属性['data-dsh-css']=样式模块
        super().__init__({
            'type':'button',
            'class':'cell',
            'data-dsh-css':样式模块,
            'role':'menuitem',
            'data-菜单行':'',
            '被点击时':点击回调,
        },
            span({'class':'cellLabel','data-dsh-css':样式模块},标签),
            span({'class':'cellValue','data-dsh-css':样式模块},取值),
            箭,
        )


class 搜索行(div):
    '搜索框与清除钮。输入与按键都在属性里'
    def __init__(自身,座位:模型选择,派生:派生规格,忙:object):
        '搜索输入框，有查询词时再带清除钮'
        框属性={
            'class':'输入框',
            'type':'text',
            'value':座位.查询,
            'placeholder':'搜索模型…',
            'aria-label':'搜索模型…',
            'role':'searchbox',
            'aria-controls':座位.标识+'-models',
            '输入中时':座位.查询改了,
            '键按下时':座位.按查询键,
        }
        #有高亮行时，搜索框指向那一行。忙的时候不能改查询
        if 派生.活跃>=0:
            框属性['aria-activedescendant']=(
                座位.标识+'-model-'+str(派生.活跃))
        if 忙:
            框属性['readOnly']=True
        框=input(框属性,样式={
            'flex':'1',
            'min-width':'0',
            'height':'22px',
            'margin':'0',
            'padding':'0',
            'border':'0',
            'outline':'none',
            'background':'transparent',
            'color':'inherit',
            'font-family':'inherit',
        })
        内子=[框]
        if 座位.查询!='':
            内子.append(清除按钮(座位,忙))
        super().__init__(
            {'class':'searchRow','data-dsh-css':样式模块},
            div(
                {'class':元素造件工具.拼类(
                    'search',
                    'searchWithQuery' if 座位.查询!='' else '',
                ),'data-dsh-css':样式模块},
                *内子,
                样式={'align-items':'center'},
            ),
        )


class 清除按钮(button):
    '搜索框右侧的清除钮'
    def __init__(自身,座位:模型选择,忙:object):
        '清除钮，忙时禁用'
        属性={
            'type':'button',
            'class':'searchClear',
            'data-dsh-css':样式模块,
            'aria-label':'清除搜索',
            '被点击时':座位.清空搜索,
            '键按下时':座位.按查询键,
        }
        if 忙:
            属性['disabled']=True
        super().__init__(属性,描边图标工具.描边图标({},'0 0 16 16',[
            'M3.5 3.5L12.5 12.5',
            'M12.5 3.5L3.5 12.5',
        ],14,常规描边))


class 错误行(div):
    '加载失败的整行。重试钮也带菜单键处理'
    def __init__(自身,座位:模型选择,错误文:object,按钮文字:str,点击回调:可调用):
        '加载失败的整行，带重试钮'
        钮=button({
            'type':'button',
            'class':'retry',
            'data-dsh-css':样式模块,
            '被点击时':点击回调,
            '键按下时':座位.按菜单键,
        },按钮文字)
        super().__init__(
            {'class':'error','data-dsh-css':样式模块},
            span({},'模型操作失败：'+str(错误文)),
            钮,
        )


class 警示行(div):
    '某个提供方目录加载失败的警告行'
    def __init__(自身,座位:模型选择,名称:object,消息:object,点击回调:可调用):
        '某个提供方目录加载失败的警告行，带重试钮'
        钮=button({
            'type':'button',
            'class':'retry',
            'data-dsh-css':样式模块,
            '被点击时':点击回调,
            '键按下时':座位.按菜单键,
        },'重试')
        super().__init__(
            {'class':'warning','data-dsh-css':样式模块},
            span({},str(名称)+' 加载失败：'+str(消息)),
            钮,
        )


class 分组节(section):
    '一个提供方的模型分组，结构与菜单组组件一致'
    def __init__(自身,座位:模型选择,组序:int,组名:str,按钮列:list):
        '一个提供方的模型分组节，结构对齐菜单组组件'
        标题标识=座位.标识+'-group-'+str(组序)
        super().__init__({
            'role':'group',
            'aria-labelledby':标题标识,
            'data-menu-group':'',
            'class':'group',
            'data-dsh-css':菜单组样式模块,
        },
            span({
                'aria-hidden':'true',
                'data-menu-group-start':'',
                'class':'start',
                'data-dsh-css':菜单组样式模块,
            }),
            div({
                'id':标题标识,
                'data-menu-group-heading':'',
                'class':'heading',
                'data-dsh-css':菜单组样式模块,
            },组名),
            *按钮列,
        )


################################ 模型选项 ################################

class 模型选项按钮(button):
    '一个模型选项。可点与否记在实例上，菜单层按它填行可点'
    def __init__(自身,座位:模型选择,提供方组:提供方规格,模型:模型规格,下标:int,状态:目录规格,派生:派生规格):
        '一个模型选项按钮。可点与否记在实例上，菜单层按它填行可点'
        当前=状态.当前
        #和当前选择同路由才算选中。高亮行另加 optionActive
        if 当前 != None and 当前.同路由(提供方组.标识,模型.标识):
            选中=True
        else:
            选中=False
        行类=元素造件工具.拼类(
            'option','modelOption',
            'selected' if 选中 else '',
            'optionActive' if 下标==派生.活跃 else '',
        )
        行属性={
            'type':'button',
            'class':行类,
            'data-dsh-css':样式模块,
            'role':'menuitemradio',
            'aria-checked':'true' if 选中 else 'false',
            'id':座位.标识+'-model-'+str(下标),
            'tabindex':'-1' if 派生.显示搜索 else '0',
            'title':模型.名称,
            'data-菜单行':'',
            '被点击时':座位.点击_模型项(提供方组.标识,模型.标识),
            '聚焦时':座位.聚焦行(下标),
            '键按下时':座位.按菜单键,
        }
        if 下标==派生.活跃:
            行属性['data-highlighted']=''
        if 派生.是否忙碌:
            行属性['disabled']=True
        自身.可点=派生.是否忙碌 is not True
        if 自身.可点 and 下标!=派生.活跃:
            行属性['鼠标移动时']=座位.移到行(下标,派生.显示搜索)
        勾子=[]
        待定=状态.待定
        if 待定 != None and 待定.同路由(提供方组.标识,模型.标识):
            勾子.append(状态点标记(状态='ongoing'))
        elif 选中:
            勾描述=描边图标集.勾描边({})
            勾描述.属性['data-dsh-css']=样式模块
            勾子.append(勾描述)
        #档位文字按模型声明拼；两项都缺席时不留空节点
        指标=渲染工具.指标段(模型)
        副本子=[
            span(
                {'class':'modelName','data-dsh-css':样式模块},
                模型.名称,
            ),
        ]
        if 指标 is not None:
            副本子.append(span(
                {'class':'modelMetrics','data-dsh-css':样式模块},
                指标,
            ))
        super().__init__(行属性,
            span(
                {'class':'optionCopy','data-dsh-css':样式模块},
                *副本子,
            ),
            span({'class':'check','data-dsh-css':样式模块},*勾子),
        )


class 力度选项按钮(button):
    '一档推理等级。可点与否记在实例上，菜单层按它填行可点'
    def __init__(自身,座位:模型选择,级:力度选项规格,下标:int,状态:目录规格,派生:派生规格):
        '一档推理等级按钮。可点与否记在实例上，菜单层按它填行可点'
        选中=派生.有效力度==级.力度
        #正在提交且力度对得上时画进行中的点，否则选中才打勾
        行属性={
            'type':'button',
            'class':元素造件工具.拼类('option','selected' if 选中 else ''),
            'data-dsh-css':样式模块,
            'role':'menuitemradio',
            'aria-checked':'true' if 选中 else 'false',
            'data-菜单行':'',
            '被点击时':座位.点击_等级项(级.力度),
            '聚焦时':座位.聚焦行(下标),
            '键按下时':座位.按菜单键,
        }
        if 座位.高亮下标==下标:
            行属性['data-highlighted']=''
        if 派生.是否忙碌:
            行属性['disabled']=True
        自身.可点=派生.是否忙碌 is not True
        勾子=[]
        待定=状态.待定
        当前=状态.当前
        if (待定 != None and 当前 != None
                and 待定.同路由(当前.提供方,当前.模型)
                and 待定.力度==级.力度):
            勾子.append(状态点标记(状态='ongoing'))
        elif 选中:
            勾描述=描边图标集.勾描边({})
            勾描述.属性['data-dsh-css']=样式模块
            勾子.append(勾描述)
        super().__init__(行属性,
            span(
                {'class':'optionCopy','data-dsh-css':样式模块},
                span(
                    {'class':'modelName','data-dsh-css':样式模块},
                    级.标签,
                ),
            ),
            span({'class':'check','data-dsh-css':样式模块},*勾子),
        )
