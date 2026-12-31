'子智能体目录树的一层行，连同行上用的线框图标与时长格式'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from ...工具.线程调度 import 线程调度器#运行中行的秒表
lazy from pywebbridge.元素 import button,div,span
lazy from pywebbridge.元素.SVG import svg
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 状态点标记
lazy from ..ui_基础界面组件 import path as 路径元素
lazy from .样式_子智能体报头谱系 import 样式模块,所有样式

__all__=[
    '线框图标','名录树行工具','名录行',
    '会话变了','会话列表变了',
]

#目录树各层共用的事实名。发布方是内核会话绑定与内核会话列表源
会话变了='session/view-invalidated'#内核 界面会话.订
会话列表变了='session/list-changed'#内核 会话列表源.订

图形命名空间='http://www.w3.org/2000/svg'
右箭头路径='M6 12L9.29289 8.70711C9.68342 8.31658 9.68342 7.68342 9.29289 7.29289L6 4'
刷新路径=(
    'M14.5001 8C14.5 9.28552 14.1188 10.5422 13.4045 11.611C12.6903 12.6799 11.6752 13.5129 10.4875 14.0049C9.29982 14.4968 7.99295 14.6255 6.73212 14.3747C5.4713 14.124 4.31314 13.505 3.4041 12.596C2.49514 11.687 1.87614 10.5288 1.62537 9.26798C1.37459 8.00716 1.50331 6.70028 1.99525 5.51261C2.48719 4.32494 3.32025 3.30981 4.3891 2.59557C5.45795 1.88134 6.71458 1.50008 8.0001 1.5C9.9001 1.5 11.7001 2.3 13.0001 3.6L14.5001 5.1',
    'M14.4999 1.5V5.1H10.8999',
)


class 线框图标(svg):
    '上游 Regular 线框图标。类名留在 svg 上'
    def __init__(自身,路径列表:object,类名:object,尺寸:int):
        属性={
            'width':str(尺寸),
            'height':str(尺寸),
            'viewBox':'0 0 16 16',
            'fill':'none',
            'strokeWidth':'1',
            'aria-hidden':'true',
        }
        if isinstance(类名,str) and 类名!='':
            属性['class']=类名
            属性['data-dsh-css']=样式模块
        划=[路径元素({'d':项,'stroke':'currentColor'}) for 项 in 路径列表]
        super().__init__(属性,*划)


@数据类(frozen=True)
class 时长部分:
    '秒、分、时、天，以及分和时的合计'
    秒数:int
    分钟:int
    小时:int
    天数:int
    合计分钟:int
    合计小时:int


class 名录树行工具:
    '目录树行上的时长拆分、叶子判定与加载行'

    @staticmethod
    def 拆时长(毫秒:int|float)->时长部分:
        '拆成秒、分、时、天和合计'
        总秒=int(max(0,毫秒)/1000)
        总分=int(总秒/60)
        总时=int(总分/60)
        return 时长部分(
            秒数=总秒%60,
            分钟=总分%60,
            小时=总时%24,
            天数=int(总时/24),
            合计分钟=总分,
            合计小时=总时,
        )

    @staticmethod
    def 已知叶子(目录:object)->bool:
        '子目录已就绪且没有条目，才是已知叶子'
        if not isinstance(目录,dict):
            return False
        return 目录.get('state')=='ready' and len(目录.get('entries') or [])==0

    @staticmethod
    def 加载行()->object:
        '目录还在加载时的一行说明'
        return div({
            'class':'notice',
            'data-dsh-css':样式模块,
        },'正在加载子智能体…')


class 名录行(组件):
    '一层目录。只展开被点开的行，运行中每秒刷新一次时长'
    __样式表__=所有样式
    需要页面能力=True#运行中行的秒表要走页级定时
    __监听事件__=(会话列表变了,会话变了)#份额由上级换，画由这一层自己刷
    必需份额=('catalog','catalogs','summaries','expanded','parentSessionId','level',
        'openChild','openChildAside','refreshProjection','toggleBranch','closeCatalog')

    def __init__(自身,属性:dict):
        '时长按当前时刻算，秒表只在有运行中行时才转'
        super().__init__(属性)
        自身.现在=当前毫秒()
        自身.钟=None

    def 有在跑(自身)->bool:
        '这一层有没有运行中的行'
        目录=自身.属性.get('catalog')
        for 条目 in (目录.get('entries') if isinstance(目录,dict) else None) or []:
            if 条目.get('activity')=='running':
                return True
        return False

    def 同步钟(自身):
        '有运行中的行才每秒跳动'
        在跑=自身.有在跑()
        if 在跑 and 自身.钟 is None:
            自身.钟=线程调度器.排间隔(1000,自身.滴答)
        elif (not 在跑) and 自身.钟 is not None:
            定时=自身.钟
            自身.钟=None
            定时()

    def 滴答(自身):
        '更新当前时刻并刷新这一层'
        自身.现在=当前毫秒()
        自身.刷新()

    def 活动毫秒(自身,条目:dict,摘要:object)->object:
        '这一行到当前时刻的活跃毫秒'
        if not isinstance(摘要,dict):
            return None
        投影值=摘要.get('projectionValues')
        时=投影值.get('subagentTiming') if isinstance(投影值,dict) else None
        if not isinstance(时,dict):
            return None
        if 时.get('active') is None:
            return 时.get('settledMs')
        if 条目.get('activity')=='running':
            结束=自身.现在
        else:
            结束=时['active']['through']
        return 时['settledMs']+max(0,结束-时['active']['since'])

    def 度量描述(自身,条目:dict,摘要:object)->object:
        '令牌与时长两段。没有就都不出现'
        投影值=摘要.get('projectionValues') if isinstance(摘要,dict) else None
        用量=投影值.get('tokenUsage') if isinstance(投影值,dict) else None
        if not isinstance(用量,dict):
            合计=None
        else:
            合计=用量['uncachedInputTokens']+用量['outputTokens']+用量['cacheReadTokens']+用量['cacheWriteTokens']
        if 合计 is None:
            令牌文=None
        else:
            def 缩放(下一:int|float)->str:
                '不到 100 保留一位小数。整数不带小数点'
                if 下一>=100:
                    return str(int(下一+0.5))
                数值=int(下一*10+0.5)/10
                if 数值==int(数值):
                    return str(int(数值))
                return str(数值)
            if 合计<1000:
                紧凑值=str(合计)
            elif 合计<1000000:
                紧凑值=缩放(合计/1000)+'K'
            else:
                紧凑值=缩放(合计/1000000)+'M'
            令牌文=紧凑值+' tok'
        毫秒=自身.活动毫秒(条目,摘要)
        段=[]
        if 令牌文 is not None:
            段.append(span({
                'class':'metricToken',
                'data-dsh-css':样式模块,
            },令牌文))
        if 毫秒 is not None:
            部分=名录树行工具.拆时长(毫秒)
            秒数=部分.秒数
            分钟=部分.分钟
            小时=部分.小时
            天数=部分.天数
            总分=部分.合计分钟
            总时=部分.合计小时
            if 天数>=365:
                年数=int(天数/365)
                月数=int((天数%365)/30)
                if 月数==0:
                    紧凑='约'+str(年数)+'年'
                else:
                    紧凑='约'+str(年数)+'年'+str(月数)+'个月'
            elif 天数>=30:
                月数=int(天数/30)
                余天=天数%30
                if 余天==0:
                    紧凑='约'+str(月数)+'个月'
                else:
                    紧凑='约'+str(月数)+'个月'+str(余天)+'天'
            elif 天数>0:
                if 小时==0:
                    紧凑=str(天数)+'天'
                else:
                    紧凑=str(天数)+'天'+str(小时)+'小时'
            elif 总时>0:
                紧凑=str(总时)+'小时'+str(分钟).zfill(2)+'分'+str(秒数).zfill(2)+'秒'
            elif 总分>0:
                紧凑=str(总分)+'分'+str(秒数).zfill(2)+'秒'
            else:
                紧凑=str(秒数)+'秒'
            部分=名录树行工具.拆时长(毫秒)
            if 部分.天数==0:
                精确=紧凑
            else:
                精确=(str(部分.天数)+'天'+str(部分.小时).zfill(2)+'小时'
                    +str(部分.分钟).zfill(2)+'分'+str(部分.秒数).zfill(2)+'秒')
            段.append(span({
                'class':'metricDuration',
                'data-dsh-css':样式模块,
                'title':'总活跃耗时：'+精确,
            },紧凑))
        if len(段)==0:
            return None
        return span({'class':'metrics','data-dsh-css':样式模块},*段)

    def 行次要文(自身,条目:dict,摘要:object,可展开:bool,展开中:bool,要打开:bool)->tuple:
        '一行右侧的次要说明。标题、迁移提示、模式与活动状态'
        #外部没有活动文案，其余按运行和完成来
        外部=条目.get('mode')=='external'
        时序=None
        标题=None
        if isinstance(摘要,dict):
            标题=摘要.get('title')
            投影值=摘要.get('projectionValues')
            if isinstance(投影值,dict):
                时序=投影值.get('subagentTiming')
        已完成=(not 外部) and 条目.get('activity')=='inactive' and isinstance(时序,dict) and 时序.get('lastTurnCompleted') is True
        if 外部:
            活动=None
        elif 条目.get('activity')=='running':
            活动='正在运行'
        elif 已完成:
            活动='已完成'
        else:
            活动='当前未运行'

        #标题、迁移或模式、活动拼成一行
        模式='可继续'
        if 外部:
            模式='外部任务'
        elif 条目.get('mode')=='unknown':
            模式='模式未知'
        elif 条目.get('mode')=='one-shot':
            模式='一次性'
        段=[]
        if 标题 is not None:
            段.append(标题)
        if 要打开:
            段.append('需要迁移')
        else:
            段.append(模式)
        if 活动 is not None:
            段.append(活动)
        return ' · '.join(段),已完成

    def 子组件(自身)->tuple:
        '展开的子层各一份；侧栏提示由 CSS 锚点定位，不另建组件'
        属性=自身.属性
        目录=属性['catalog']
        目录表=属性['catalogs']
        当前标识=属性.get('currentSessionId')
        层级=属性['level']
        已展开=属性['expanded']
        声明=[]
        for 条目 in (目录.get('entries') if isinstance(目录,dict) else None) or []:
            子目录=目录表.get(条目['id']) if isinstance(目录表,dict) else None
            if 条目['id'] not in 已展开 or 子目录 is None:
                continue
            声明.append(('子'+str(条目['id']),名录行,{
                'parentSessionId':条目['id'],
                'currentSessionId':当前标识,
                'catalog':子目录,
                'catalogs':目录表,
                'summaries':属性['summaries'],
                'expanded':已展开,
                'level':层级+1,
                'openChild':属性['openChild'],
                'openChildAside':属性['openChildAside'],
                'refreshProjection':属性['refreshProjection'],
                'toggleBranch':属性['toggleBranch'],
                'closeCatalog':属性['closeCatalog'],
            }))
        return tuple(声明)

    def 渲染(自身)->object:
        '按这一层的条目画出树行'
        #有运行中的行才让秒表转着
        自身.同步钟()
        属性=自身.属性
        目录=属性['catalog']
        目录表=属性['catalogs']
        摘要表=属性['summaries']
        已展开=属性['expanded']
        父会话标识=属性['parentSessionId']
        当前标识=属性.get('currentSessionId')
        层级=属性['level']

        #有可展开的内部行时，给叶子留出披露空位
        目录子项=目录.get('entries') if isinstance(目录,dict) else None
        空载=isinstance(目录,dict) and 目录.get('state')=='loading' and len(目录子项 or [])==0
        留出披露=False
        片段=[]
        for 条目 in 目录子项 or []:
            子目录=目录表.get(条目['id']) if isinstance(目录表,dict) else None
            摘要=摘要表.get(条目['id']) if isinstance(摘要表,dict) else None
            格式=摘要.get('formatStatus') if isinstance(摘要,dict) else None
            子态=子目录.get('state') if isinstance(子目录,dict) else None
            if (条目.get('mode')!='external' and not 名录树行工具.已知叶子(子目录)
                    and 格式!='migration-required' and 子态!='migration-required'):
                留出披露=True
                break

        #加载和失败先占一行，再逐条画树行
        if 空载:
            片段.append(名录树行工具.加载行())
        if isinstance(目录,dict) and 目录.get('state')=='error':
            错误=目录.get('error')
            错误文=None
            if isinstance(错误,dict) and isinstance(错误.get('message'),str) and 错误.get('message')!='':
                错误文=错误['message']
            elif 错误 is not None and isinstance(getattr(错误,'message',None),str) and 错误.message!='':
                错误文=错误.message
            if 错误文 is None:
                错误文='无法加载子智能体'

            def 点击_重试按钮(_事件:object=None,钉父:object=父会话标识):
                '再拉这一层的投影'
                属性['refreshProjection'](钉父)
            片段.append(div({'class':'error','data-dsh-css':样式模块},
                span({},错误文),
                button({
                    'type':'button',
                    'class':'refresh',
                    'data-dsh-css':样式模块,
                    '被点击时':点击_重试按钮,
                },线框图标(刷新路径,None,14),'重试'),
            ))
        for 条目 in 目录子项 or []:
            片段.append(自身.计算行(条目,留出披露,当前标识,层级))
        组属性={
            'class':'children',
            'data-dsh-css':样式模块,
            'role':'group',
        }
        if 空载:
            组属性['aria-busy']='true'
        return div(组属性,*片段)

    def 计算行(自身,条目:dict,留出披露:bool,当前标识:object,层级:int)->object:
        '一行子会话，展开时再挂下一层'
        #先判定能不能展开，以及要不要迁移
        属性=自身.属性
        目录表=属性['catalogs']
        摘要表=属性['summaries']
        已展开=属性['expanded']
        父会话标识=属性['parentSessionId']
        外部=条目.get('mode')=='external'
        子目录=目录表.get(条目['id']) if isinstance(目录表,dict) else None
        是当前=条目.get('id')==当前标识
        已知=外部 or 名录树行工具.已知叶子(子目录)
        摘要=摘要表.get(条目['id']) if isinstance(摘要表,dict) else None
        格式=摘要.get('formatStatus') if isinstance(摘要,dict) else None
        子态=子目录.get('state') if isinstance(子目录,dict) else None
        要打开=格式=='migration-required' or 子态=='migration-required'
        可展开=(not 已知) and (not 要打开)
        展开中=可展开 and 条目['id'] in 已展开
        子加载=(子目录 is None
            or (isinstance(子目录,dict) and 子目录.get('state')=='loading'
                and len(子目录.get('entries') or [])==0))
        标签=条目['label'] if 条目.get('label') is not None else 条目['id']
        次要,已完成=自身.行次要文(条目,摘要,可展开,展开中,要打开)

        #外部行不可点，当前行和可展开行写入无障碍标记
        行属性={
            'class':'row',
            'data-dsh-css':样式模块,
            'role':'treeitem',
            'aria-level':str(层级),
        }
        if 外部:
            行属性['tabindex']='-1'
            行属性['aria-disabled']='true'
        else:
            行属性['tabindex']='0'
        if 是当前:
            行属性['aria-current']='true'
        if 可展开:
            行属性['aria-expanded']='true' if 展开中 else 'false'

        #可展开才放箭头，运行和完成用状态点
        行子=[]
        if not 可展开:
            if 留出披露:
                行子.append(span({
                    'class':'disclosureSpace',
                    'data-dsh-css':样式模块,
                }))
        else:
            if 展开中:
                披露类='disclosure disclosureOpen'
                披露名='收起 '+str(标签)+' 的下级子智能体'
            else:
                披露类='disclosure'
                披露名='展开 '+str(标签)+' 的下级子智能体'

            def 点击_披露按钮(事件:object=None,钉条:dict=条目):
                '展开或收起这一枝'
                if 事件 is not None:
                    事件.preventDefault()
                    事件.stopPropagation()
                属性['toggleBranch'](钉条['id'])
            行子.append(button({
                'class':披露类,
                'data-dsh-css':样式模块,
                'type':'button',
                'tabindex':'-1',
                'aria-label':披露名,
                '被点击时':点击_披露按钮,
            },线框图标((右箭头路径,),None,14)))
        if 条目.get('activity')=='running':
            点态='ongoing'
        elif 已完成:
            点态='done'
        else:
            点态='idle'
        名类='label currentLabel' if 是当前 else 'label'
        点区子=[
            span({'class':'rowActivitySlot','data-dsh-css':样式模块},状态点标记(状态=点态)),
            span({'class':'content','data-dsh-css':样式模块},
                span({'class':名类,'data-dsh-css':样式模块},str(标签)),
                span({'class':'summary','data-dsh-css':样式模块},次要),
            ),
        ]
        度量=自身.度量描述(条目,摘要)
        if 度量 is not None:
            点区子.append(度量)

        #不是当前的内部行才给侧栏打开
        if (not 是当前) and (not 外部):
            def 点击_侧栏按钮(事件:object=None,钉条:dict=条目):
                '在侧栏新窗格打开，并关掉目录'
                if 事件 is not None:
                    事件.preventDefault()
                    事件.stopPropagation()
                属性['openChildAside']({
                    'parentSessionId':父会话标识,
                    'childSessionId':钉条['id'],
                    'mode':钉条['mode'],
                })
                属性['closeCatalog']()

            def 侧栏按键(事件:object):
                '不把按键冒泡成行的打开'
                事件.stopPropagation()
            点区子.append(button({
                'class':'sidebarButton',
                'data-dsh-css':样式模块,
                'type':'button',
                'aria-label':'在侧边栏打开 '+str(标签),
                'title':'在侧边栏打开 '+str(标签),
                '被点击时':点击_侧栏按钮,
                '键按下时':侧栏按键,
            },线框图标((右箭头路径,),None,14)))

        #点击或回车打开子会话；展开时再挂下一层
        def 打开本行(_事件:object=None):
            '外部行不能打开。其余打开子会话并关掉目录'
            if 外部:
                return
            属性['openChild']({
                'parentSessionId':父会话标识,
                'childSessionId':条目['id'],
                'mode':条目['mode'],
            })
            属性['closeCatalog']()

        def 行按键(事件:object):
            '回车或空格打开。左右方向键展开或收起'
            if 事件.key=='Enter' or 事件.key==' ':
                事件.preventDefault()
                事件.stopPropagation()
                打开本行()
            elif (事件.key=='ArrowRight' and 可展开 and not 展开中) or (事件.key=='ArrowLeft' and 展开中):
                事件.preventDefault()
                事件.stopPropagation()
                属性['toggleBranch'](条目['id'])
        行=div(
            {**行属性,'被点击时':打开本行,'键按下时':行按键},
            div({'class':'clickarea','data-dsh-css':样式模块},*点区子),
        )
        组属性={
            'class':'children',
            'data-dsh-css':样式模块,
            'role':'group',
        }
        if 展开中:
            if 子加载:
                组属性['aria-busy']='true'
            子坑=自身.取坑('子'+str(条目['id']))
            if 子坑 is None:
                组=div(组属性,名录树行工具.加载行())
            else:
                组=div(组属性,子坑)
            return div({'class':'node','data-dsh-css':样式模块},行,组)
        return div({'class':'node','data-dsh-css':样式模块},行)

    def 拆除(自身):
        '停表，再让基类收根'
        定时=自身.钟
        自身.钟=None
        if 定时 is not None:
            定时()
        super().拆除()
