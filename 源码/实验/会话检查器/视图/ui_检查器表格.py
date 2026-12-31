'会话日志和对话分组共用的表格'
from __future__ import annotations
lazy import datetime
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,li,nav,ol,p,section,span,table,tbody,td,th,thead,tr
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..样式_检查器 import 样式模块,所有样式
lazy from .表格模型 import 检查器表格层级,检查器行工具
lazy from .格式 import 检查器预览工具
lazy from .原始json import 检查器json书写器
lazy from .类型筛选 import 检查器类型筛选
lazy from .ui_类型筛选器 import 类型筛选器
lazy from .ui_检查器详情 import 检查器详情
lazy from .ui_检查器对象树 import 检查器json树,检查器对象树
lazy from .会话日志.模型 import 日志模型变了
lazy from .聊天节点.模型 import 聊天模型变了

__all__=['检查器表格']

会话快照变了='session/view-invalidated'#界面会话.订 监听的事件


@数据类(frozen=True)
class 行内容:
    '一行要画出来的全部文字与状态'
    记录行: dict
    身份: str
    类型: str
    位置: str
    时间: object
    摘要: str
    选中: bool
    合着: bool
    分支: bool
    上下文: bool
    深度: int
    切换: object
    选择: object


class 数据行(tr):
    '表格里的一行'
    def __init__(自身,内容:行内容):
        '按这一行的内容一次画出序号、类型、位置、可选时间和预览'
        #选中和上下文行用类名标出来
        行属性={'data-dsh-css':样式模块,'aria-selected':'true' if 内容.选中 else 'false'}
        类名=[]
        if 内容.选中:
            类名.append('selected')
        if 内容.上下文:
            类名.append('contextRow')
        if len(类名)>0:
            行属性['class']=' '.join(类名)
        if 内容.上下文:
            行属性['data-inspector-context']=''
            行属性['title']='匹配记录的父级上下文'
        身份字=span(
            {'data-dsh-css':样式模块,'class':'identityText','tabindex':'0','title':内容.身份},
            内容.身份,
        )
        #展开钮、类型和预览都点在这一行上
        类型子=[]
        if 内容.分支:
            def 点击_展开按钮(事件:object):
                '把这一行交给表格'
                内容.切换(内容.记录行)

            类型子.append(button(
                {
                    'data-dsh-css':样式模块,
                    'class':'disclosure',
                    'type':'button',
                    'aria-label':'展开子行' if 内容.合着 else '收起子行',
                    'aria-expanded':'false' if 内容.合着 else 'true',
                    '被点击时':点击_展开按钮,
                },
                '▸' if 内容.合着 else '▾',
            ))

        def 点击_行(事件:object):
            '选中这一行'
            内容.选择(内容.记录行['key'])

        类型子.append(button(
            {'data-dsh-css':样式模块,'class':'record','type':'button','被点击时':点击_行},
            内容.类型,
        ))

        def 点击_预览按钮(事件:object):
            '预览格也选中这一行'
            内容.选择(内容.记录行['key'])

        预览钮=button(
            {'data-dsh-css':样式模块,'class':'preview','type':'button','被点击时':点击_预览按钮},
            内容.摘要,
        )
        行子=[
            td({'data-dsh-css':样式模块,'class':'identity'},身份字),
            td(
                {'data-dsh-css':样式模块},
                *类型子,
                样式={'行起始内边距':str(8+内容.深度*20)+'px'},
            ),
            数据格(内容.位置),
        ]
        if 内容.时间 is not None:
            行子.append(数据格(内容.时间))
        行子.append(数据格(预览钮))
        super().__init__(行属性,*行子)


class 数据格(td):
    '只带样式模块的数据格。位置、时间和预览三列共用'
    def __init__(自身,*子节点:object):
        '样式固定在元素里，调用处只给内容'
        super().__init__({'data-dsh-css':样式模块},*子节点)


class 类型表头(div):
    '类型列的标题格。筛选器根挂上时就多一个子节点'
    def __init__(自身,筛选器根:object=None):
        '筛选器根由渲染器交回，没有就只写标题'
        子节点=[span({},'类型')]
        if 筛选器根 != None:
            子节点.append(筛选器根)
        super().__init__({'data-dsh-css':样式模块,'class':'typeHeader'},*子节点)


class 检查器表格(组件):
    '分页的层级表。行键稳定，选中后看原始数据'
    __样式表__=所有样式
    必需份额=('模型','会话','typeOf','loadOlder')
    __监听事件__=(日志模型变了,聊天模型变了,会话快照变了)

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存选择、展开与对象栈，节点全由描述建'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.失败=None#加载更早的失败
        自身.选中=None#选中行键
        自身.对象历史=None#对象导航栈
        自身.已应用选取=None#已经处理过的点选
        自身.披露={}#手动展开，键是行键
        自身.类型查询=''#已确认的类型片段

    def 读行(自身)->list:
        '当前全部行，不经筛选'
        return list(自身.属性['模型'].读快照() or [])

    def 读记录(自身,行键:str)->object:
        '单行记录。模型交出这一行的记录源'
        源=自身.属性['模型'].行记录(行键)
        if 源 is None:
            return None
        return 源.读快照()

    def 当前记录(自身)->object:
        '选中行的记录'
        return 自身.读记录(自身.选中 or '')

    def 建议(自身,查询:str)->list:
        '从全部已加载行取候选'
        return 检查器类型筛选(查询).建议(自身.读行(),自身.属性['typeOf'])

    def 套用筛选(自身,查询:str):
        '确认后清掉选中与手动展开'
        自身.类型查询=检查器类型筛选(查询).查询
        自身.披露={}
        自身.选中=None
        自身.对象历史=None
        自身.刷新()

    def 切换(自身,记录行:dict):
        '反转这一行的折叠'
        自身.披露[记录行['key']]={
            'state':记录行.get('disclosure'),
            'collapsed':not 检查器行工具.检查器行已折叠(记录行,自身.披露),
        }
        自身.刷新()

    def 选择(自身,行键:str):
        '选中行，清掉对象栈'
        自身.选中=行键
        自身.对象历史=None
        自身.刷新()

    def 定位行(自身,行键:str,全部行:list,过滤行:list,筛选:检查器类型筛选):
        '展开祖先。行被筛选藏住时先清掉筛选'
        清筛选=筛选.生效 and not any(记录行['key']==行键 for 记录行 in 过滤行)
        if 清筛选:
            自身.类型查询=''
        自身.选中=行键
        来源=全部行 if 清筛选 else 过滤行
        按键={}
        for 记录行 in 来源:
            按键[记录行['key']]=记录行
        父键=按键.get(行键,{}).get('parent')
        while 父键 is not None:
            记录行=按键.get(父键)
            if 记录行 is None:
                break
            自身.披露[父键]={'state':记录行.get('disclosure'),'collapsed':False}
            父键=记录行.get('parent')

    def 导航(自身,引用:dict):
        '压入对象栈，行还在就展开到那一行'
        记录=自身.当前记录()
        行标签=(str(记录.get('type') or '') if isinstance(记录,dict) else '')+' · '+(str(记录.get('identity')) if isinstance(记录,dict) and 记录.get('identity') is not None else str(自身.选中))
        先前=自身.对象历史
        自身.对象历史={
            'rootKey':自身.选中 if 先前 is None else 先前.get('rootKey'),
            'rootLabel':行标签 if 先前 is None else 先前.get('rootLabel'),
            'references':list(先前.get('references') if 先前 is not None else [])+[引用],
        }
        if 引用.get('rowKey') is not None:
            全部=自身.读行()
            筛选=检查器类型筛选(自身.类型查询)
            过滤=筛选.套用(全部,自身.属性['typeOf'])
            自身.定位行(引用['rowKey'],全部,过滤['rows'],筛选)
        自身.刷新()

    def 回到(自身,下标:int):
        '面包屑回到某一层'
        历史=自身.对象历史
        if 历史 is None:
            return
        引用=None if 下标==0 else 历史['references'][下标-1]
        行键=历史['rootKey'] if 下标==0 else (None if 引用 is None else 引用.get('rowKey'))
        if 下标==0:
            自身.对象历史=None
        else:
            自身.对象历史={
                'rootKey':历史['rootKey'],
                'rootLabel':历史['rootLabel'],
                'references':历史['references'][:下标],
            }
        if 行键 is not None:
            全部=自身.读行()
            筛选=检查器类型筛选(自身.类型查询)
            过滤=筛选.套用(全部,自身.属性['typeOf'])
            自身.定位行(行键,全部,过滤['rows'],筛选)
        自身.刷新()

    def 关闭详情(自身):
        '关掉详情和对象栈'
        自身.选中=None
        自身.对象历史=None
        自身.刷新()

    def 点击_更早按钮(自身,事件:object):
        '翻页。失败留在表上'
        自身.失败=None
        try:
            自身.属性['loadOlder']()
        except Exception as 错误:
            自身.失败=str(错误)
        自身.刷新()

    def 算本轮(自身):
        '读行、套筛选、算层级，把这一轮要画的东西一次算好'
        #外部点选先展开到那一行
        属性=自身.属性
        全部=自身.读行()
        会话快照=属性['会话'].读快照()
        还有更多=会话快照 != None and 会话快照.还有更早 is True
        加载中=会话快照 != None and 会话快照.正在加载更早 is True
        打开错误=None if 会话快照 == None else 会话快照.打开错误
        选取=属性.get('pickedRow')
        if 选取 is not None and 自身.已应用选取 is not 选取 and any(记录行['key']==选取.get('key') for 记录行 in 全部):
            自身.已应用选取=选取
            自身.对象历史=None
            筛选前=检查器类型筛选(自身.类型查询)
            过滤前=筛选前.套用(全部,属性['typeOf'])
            自身.定位行(选取['key'],全部,过滤前['rows'],筛选前)
        筛选=检查器类型筛选(自身.类型查询)
        过滤=筛选.套用(全部,属性['typeOf'])
        层级=检查器表格层级(过滤['rows'],自身.披露)
        #打开错误盖过翻页失败，筛选生效时计数带上匹配数
        错误文=自身.失败
        if 错误文 is None and 打开错误 is not None:
            if isinstance(打开错误,dict):
                错误文=打开错误.get('message')
            else:
                错误文=getattr(打开错误,'message',None) or str(打开错误)
        计数=str(len(过滤['matches']))+' / '+str(len(全部)) if 筛选.生效 else str(len(全部))
        自身.本轮={
            '全部':全部,'过滤':过滤,'筛选':筛选,'层级':层级,
            '还有更多':还有更多,'加载中':加载中,'错误':错误文,
            '计数':计数,'列数':5 if 属性.get('showTime') else 4,
            '标题':属性.get('title') or '',
            '显示时间':属性.get('showTime') is True,
        }

    def 渲染(自身)->object:
        '工具栏、通知、表与详情一次交出'
        自身.算本轮()
        本轮=自身.本轮
        属性=自身.属性
        标题=本轮['标题']
        #左侧是模式和计数，还能翻更早
        左侧子=[]
        选择器=属性.get('modeSelector')
        if 选择器 is not None:
            左侧子.append(选择器)
            左侧子.append(' · ')
        else:
            左侧子.append(标题+' · ')
        左侧子.append(本轮['计数'])
        工具栏子=[span({},*左侧子)]
        if 本轮['加载中'] or 本轮['还有更多']:
            工具栏子.append(button(
                {
                    'type':'button',
                    'disabled':True if 本轮['加载中'] else None,
                    '被点击时':自身.点击_更早按钮,
                },
                '加载中…' if 本轮['加载中'] else '加载更早',
            ))
        工具栏=div({'data-dsh-css':样式模块,'class':'toolbar'},*工具栏子)
        #表头、空状态和详情坑按这一轮拼进外壳
        标题盒=类型表头(自身.取坑('筛选器'))
        表头子=[
            th({'data-dsh-css':样式模块,'class':'idColumn'},'序号'),
            th({'data-dsh-css':样式模块,'class':'typeColumn'},标题盒),
            th({'data-dsh-css':样式模块,'class':'locationColumn'},'T/S'),
        ]
        if 本轮['显示时间']:
            表头子.append(th({'data-dsh-css':样式模块,'class':'timeColumn'},'时间 (UTC)'))
        表头子.append(th({'data-dsh-css':样式模块},'数据'))
        数据表=table(
            {
                'data-dsh-css':样式模块,
                'class':'table',
                'aria-label':标题,
                'aria-rowcount':str(len(本轮['层级'].可见行)+1),
            },
            thead({},tr({'data-dsh-css':样式模块},*表头子)),
            tbody({},*自身.画行(本轮)),
        )
        滚动子=[数据表]
        if len(本轮['层级'].可见行)==0:
            滚动子.append(p({'data-dsh-css':样式模块,'class':'empty'},'暂无记录'))
        滚动=div(
            {'data-dsh-css':样式模块,'class':'scroller','data-scroller':''},
            *滚动子,
        )
        子=[工具栏]
        说明=属性.get('notice')
        if 说明 is not None:
            子.append(div({'data-dsh-css':样式模块,'class':'pickNotice','role':'status'},说明))
        if 本轮['错误'] is not None:
            子.append(p({'role':'alert'},str(本轮['错误'])))
        子.append(滚动)
        详情坑=自身.取坑('详情')
        if 详情坑 is not None:
            子.append(详情坑)
        return section({
            'class':'root',
            'data-dsh-css':样式模块,
            'aria-label':属性.get('title') or '',
        },*子)

    def 画行(自身,本轮:dict)->list:
        '整份可见行。展开、筛选与选中都写在这一轮的行上'
        层级=本轮['层级']
        过滤=本轮['过滤']
        筛选=本轮['筛选']
        子列=[]
        #合上的推理块用折叠摘要。时刻是毫秒，布尔不能当时间
        for 记录行 in 层级.可见行:
            记录=自身.读记录(记录行['key'])
            合着=检查器行工具.检查器行已折叠(记录行,自身.披露)
            摘要=''
            if isinstance(记录,dict):
                if 合着 and 记录.get('collapsedSummary') is not None:
                    摘要=str(记录.get('collapsedSummary'))
                elif 记录.get('summary') is not None:
                    摘要=str(记录.get('summary'))
                else:
                    摘要=检查器预览工具.检查器预览(记录.get('value'))
            身份='' if not isinstance(记录,dict) or 记录.get('identity') is None else str(记录.get('identity'))
            类型文='' if not isinstance(记录,dict) else str(记录.get('type') or '')
            位置文='' if not isinstance(记录,dict) else str(记录.get('location') or '')
            时间文=None
            if 本轮['显示时间']:
                时间文=''
                时刻=None if not isinstance(记录,dict) else 记录.get('time')
                if isinstance(时刻,(int,float)) and not isinstance(时刻,bool):
                    时间文=datetime.datetime.fromtimestamp(时刻/1000,datetime.timezone.utc).strftime('%H:%M:%S.%f')[:12]
            子列.append(数据行(行内容(
                记录行=记录行,
                身份=身份,
                类型=类型文,
                位置=位置文,
                时间=时间文,
                摘要=摘要,
                选中=记录行['key']==自身.选中,
                合着=合着,
                分支=层级.是分支(记录行['key']),
                上下文=筛选.生效 and 记录行['key'] not in 过滤['matches'],
                深度=记录行.get('depth',0),
                切换=自身.切换,
                选择=自身.选择,
            )))
        return 子列

    def 子组件(自身)->tuple:
        '类型筛选按钮常驻，选中时还有原始数据面板'
        声明=[('筛选器',类型筛选器,{
            'value':自身.类型查询,
            'suggest':自身.建议,
            'apply':自身.套用筛选,
        })]
        if 自身.选中 is not None:
            声明.append(('详情',检查器详情,自身.详情份额()))
        return tuple(声明)

    def 详情份额(自身)->dict:
        '选中记录的原始数据面板份额。对象与 JSON 两种树都走树类与树份额'
        属性=自身.属性
        详情数据=自身.详情数据()
        份额={
            'text':详情数据['文本'],
            'failed':详情数据['失败'],
            '导航条':自身.导航条描述(详情数据),
            'close':自身.关闭详情,
        }
        if 详情数据['对象引用'] is not None:
            份额['树类']=检查器对象树
            份额['树份额']={
                'value':详情数据['原值'],
                '对象引用':详情数据['对象引用'],
                '对象源':属性['模型'],
                'navigation':{'reference':详情数据['对象引用'],'navigate':自身.导航},
            }
        elif 详情数据['记录'] is not None and not 详情数据['详情']['failed']:
            份额['树类']=检查器json树
            份额['树份额']={'text':详情数据['详情']['text']}
        return 份额

    def 详情数据(自身)->dict:
        '选中记录的详情文本、对象树根值和对象引用'
        记录=自身.当前记录()
        对象引用=自身.属性.get('对象引用')
        原值=None if 对象引用 is not None else (None if not isinstance(记录,dict) else 记录.get('value'))
        try:
            详情={'text':检查器json书写器().写入(原值),'failed':False}
        except Exception as 错误:
            详情={'text':str(错误),'failed':True}
        if 记录 is None:
            文本='该记录已移除或结算，请选择当前记录。'
            失败=False
        elif 详情['failed']:
            文本='无法序列化这条记录，可以选择其他记录继续查看。\n'+详情['text']
            失败=True
        else:
            文本=详情['text']
            失败=详情['failed']
        原值=None
        当前引用=None
        if 对象引用 is not None:
            历史=自身.对象历史
            if 历史 is not None and len(历史.get('references') or [])>0:
                当前引用=历史['references'][-1]
            原值=记录.get('value') if isinstance(记录,dict) else None
            if 当前引用 is not None:
                原值=当前引用['read']()
        return {
            '记录':记录,'对象引用':对象引用,'详情':详情,
            '文本':文本,'失败':失败,'原值':原值,'引用':当前引用,
        }

    def 导航条描述(自身,详情数据:dict)->object:
        '对象导航的面包屑。日志模式没有导航条'
        if 详情数据['对象引用'] is None:
            return None
        历史=自身.对象历史
        记录=详情数据['记录']
        if 记录 is None and 历史 is None:
            return None
        #根标签用当前行，后面接对象种类
        行标签=''
        if isinstance(记录,dict):
            行标签=str(记录.get('type') or '')+' · '+str(记录.get('identity') if 记录.get('identity') is not None else 自身.选中)
        else:
            行标签=' · '+str(自身.选中)
        屑列表=[历史['rootLabel'] if 历史 is not None else 行标签]
        种类表={
            'node':'Node','nodeData':'Node Data','group':'Group','groupData':'Group Data',
            'turn':'Turn','turnData':'Turn Data','step':'Step','stepData':'Step Data',
        }
        for 引用 in (历史.get('references') if 历史 is not None else []) or []:
            种类=引用.get('kind')
            屑列表.append(种类表.get(种类,种类 or '')+' · '+str(引用.get('identity')))
        #当前层不可点，前面的层回到那一截栈
        项列=[]
        for 下标,标签 in enumerate(屑列表):
            最后=下标==len(屑列表)-1
            钮属性={'type':'button','title':标签}
            if 最后:
                钮属性['disabled']=''
                钮属性['aria-current']='page'

            def 点击_路径层(事件:object,层序:int=下标):
                '回到这一层'
                自身.回到(层序)

            钮属性['被点击时']=点击_路径层
            层按钮=button(钮属性,标签)
            屑子=[]
            if 下标>0:
                屑子.append(span({'aria-hidden':'true'},'›'))
            屑子.append(层按钮)
            项列.append(li({},*屑子))
        return nav(
            {'data-dsh-css':样式模块,'class':'objectBreadcrumbs','aria-label':'原始数据导航'},
            ol({},*项列),
        )
