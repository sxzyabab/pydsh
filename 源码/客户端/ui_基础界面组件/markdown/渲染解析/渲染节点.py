'渲染节点：文法与 TeX 后端装载、链接净化与引用表、mdast→视图节点'
import re#语言 id 截断
from urllib.parse import urlparse as 解析URL#协议检查
from ...异常 import 基础界面错误,去掉绝对路径

__all__=[#仅中文公开名
    '解析GFM','解析GFM含数学','装载流式解析','装载定稿解析',
    '渲染TeX到树','装载TeX渲染','样式对象',
    '净化链接','远端图片地址','归一化URI','建引用目标','收集引用目标','渲染安全链',
    '渲染锚','行内代码Http地址','渲染图','引用后缀',
    '渲染块列表','包块子节点','渲染脚注区',
]

_流式解析=None#流式臂后端
_定稿解析=None#定稿臂后端

def 装载流式解析(函数):
    '供宿主挂上 fromMarkdown(GFM+CJK) 或等价实现'
    global _流式解析
    _流式解析=函数

def 装载定稿解析(函数):
    '宿主挂 fromMarkdown(GFM+CJK+定界符+数学)。'
    global _定稿解析
    _定稿解析=函数

def 解析GFM(文本):
    '不含数学；不完整 TeX 不会在流式过程中闪错'
    if _流式解析 is None:
        raise 基础界面错误('基础界面组件：GFM 解析后端还没有装上')
    return _流式解析(文本)

def 解析GFM含数学(文本):
    'GFM + 兼容定界符 + TeX 数学'
    if _定稿解析 is None:
        raise 基础界面错误('基础界面组件：GFM 加数学解析后端还没有装上')
    return _定稿解析(文本)

_成串=None#宿主：TeX→HTML 字符串；(源文,展示模式,选项dict)→str
_HTML到树=None#宿主：HTML 字符串→子节点列表

def 装载TeX渲染(成串=None,HTML到树=None):
    '挂上 renderToString 与 DOMParser→树；两臂都要'
    global _成串,_HTML到树
    if 成串 is not None:
        _成串=成串
    if HTML到树 is not None:
        _HTML到树=HTML到树

def 样式对象(css文本):
    'KaTeX 只发 kebab-case；键保持原样，元素构造器直接收'
    样式={}
    for 声明 in css文本.split(';'):
        冒号=声明.find(':')
        if 冒号==-1:
            continue
        样式[声明[:冒号].strip()]=声明[冒号+1:].strip()
    return 样式

def 渲染TeX到树(源文,展示模式):
    '三臂：严格→strict ignore→错误 span'
    if _成串 is None or _HTML到树 is None:
        raise 基础界面错误('基础界面组件：TeX 渲染后端还没有装上')
    首错=None
    try:
        html=_成串(源文,展示模式,{'throwOnError':True})
    except Exception as 错:#KaTeX 后端错误类型未定，收不窄
        首错=错
        try:
            html=_成串(源文,展示模式,{'strict':'ignore','throwOnError':False})
        except Exception as 再错:#KaTeX 后端错误类型未定，收不窄
            说明=去掉绝对路径(首错)
            再说明=去掉绝对路径(再错)
            if 再说明!='' and 再说明!=说明:
                说明=再说明 if 说明=='' else 说明+' '+再说明
            return [{
                'type':'element','tag':'span',
                'props':{
                    'class':'katex-error',
                    'style':{'color':'#cc0000'},
                    'title':说明,
                },
                'children':[源文],
            }]
    return _HTML到树(html)

def 净化链接(网址):
    'http/https/mailto 放行；相对与其余方案空串'
    try:
        方案=解析URL(网址).scheme.lower()
    except (TypeError,ValueError,AttributeError):
        return ''
    if 方案 in ('http','https','mailto'):
        return 网址
    return ''

def 远端图片地址(网址):
    '非绝对或非 http(s) 则 None'
    try:
        方案=解析URL(网址).scheme.lower()
    except (TypeError,ValueError,AttributeError):
        return None
    return 网址 if 方案 in ('http','https') else None

def 归一化URI(网址):
    '空/空白原样；其余 strip'
    if 网址 is None:
        return ''
    return str(网址).strip()

def 建引用目标():
    'definitions / footnotes 两张映射'
    return {'definitions':{},'footnotes':{}}

def 收集引用目标(节点列表,目标):
    '同标识首个定义胜出（CommonMark）。节点为 mdast dict'
    序列=节点列表 if 节点列表 is not None else []
    for 节点 in 序列:
        种=节点.get('type')
        if 种=='definition':
            原=节点.get('identifier')
            原='' if 原 is None else 原
            标识=str(原).upper()
            if 标识!='' and 标识 not in 目标['definitions']:
                目标['definitions'][标识]=节点
        elif 种=='footnoteDefinition':
            原=节点.get('identifier')
            原='' if 原 is None else 原
            标识=str(原).upper()
            if 标识!='' and 标识 not in 目标['footnotes']:
                目标['footnotes'][标识]=节点
        子=节点.get('children')
        if 子 is not None:#有子；空表仍递归（JS 空数组为真）
            收集引用目标(子,目标)

def 渲染安全链(网址,子节点列表,键):
    '不合法则解包为片'
    安=净化链接(网址)
    if 安=='':
        return {'type':'fragment','key':键,'children':子节点列表}
    外=解析URL(安).scheme.lower() in ('http','https')
    属性={'href':安}
    if 外:
        属性['target']='_blank'
        属性['rel']='noopener noreferrer'
    return {'type':'element','tag':'a','key':键,'props':属性,'children':子节点列表}

def 渲染锚(网址,子节点列表,键):
    '先归一化再白名单'
    return 渲染安全链(归一化URI(网址),子节点列表,键)

def 行内代码Http地址(值):
    '有首尾空白则否'
    if 值.strip()!=值:
        return None
    try:
        方案=解析URL(值).scheme.lower()
    except (TypeError,ValueError,AttributeError):
        return None
    return 值 if 方案 in ('http','https') else None

def 渲染图(网址,替代,键):
    '非远端则只画 alt'
    源=远端图片地址(净化链接(归一化URI(网址)))
    if 源 is None:
        return {'type':'element','tag':'span','key':键,'props':{'class':'imageAlt'},'children':[替代]}
    return {'type':'element','tag':'img','key':键,'props':{
        'class':'image','src':源,'alt':替代,
        'loading':'lazy','decoding':'async','referrerPolicy':'no-referrer',
    }}

def 引用后缀(节点):
    'collapsed/full/shortcut'
    形=节点.get('referenceType')
    if 形=='collapsed':
        return '][]'
    if 形=='full':
        标=节点.get('label')
        if 标 is None:#回退 identifier
            标=节点.get('identifier')
            标='' if 标 is None else 标
        return ']['+str(标)+']'
    return ']'

def 渲染块列表(块列表,上下文):
    '空渲染丢弃，对齐原管线子列表。块为 {node,key} dict'
    出=[]
    序列=块列表 if 块列表 is not None else []
    for 块 in 序列:
        节点=块.get('node')
        键=块.get('key')
        元=渲染节点(节点,键,上下文)
        if 元 is not None:
            出.append(元)
    return 出

def 包块子节点(元素列表,边):
    'edges 时两端也插换行（hast loose wrap）'
    序列=元素列表 if 元素列表 is not None else []
    包=[]
    for 元 in 序列:
        if 边 or len(包)>0:
            包.append('\n')
        包.append(元)
    if 边 and len(序列)>0:
        包.append('\n')
    return 包

def 渲染子节点(节点列表,上下文):
    '带下标作 key'
    序列=节点列表 if 节点列表 is not None else []
    return [渲染节点(节点,下标,上下文) for 下标,节点 in enumerate(序列)]

def 渲染节点(节点,键,上下文):
    'merge-extensible 未映射类型返回 None。节点为 mdast dict'
    if 节点 is None:
        return None
    种=节点.get('type')
    子=节点.get('children')
    #字面、段落、标题和分隔映成元素
    if 种=='text':
        return 节点.get('value')
    if 种=='paragraph':
        return {'type':'element','tag':'p','key':键,'children':渲染子节点(子,上下文)}
    if 种=='heading':
        深=节点.get('depth')#级；缺席 ?? 1
        深=1 if 深 is None else 深
        return {'type':'element','tag':'h'+str(深),'key':键,'children':渲染子节点(子,上下文)}
    if 种=='blockquote':
        包=包块子节点([c for c in 渲染子节点(子,上下文) if c is not None],True)
        return {'type':'element','tag':'blockquote','key':键,'children':包}
    if 种=='thematicBreak':
        return {'type':'element','tag':'hr','key':键}
    if 种=='break':
        return {'type':'fragment','key':键,'children':[{'type':'element','tag':'br'},'\n']}
    #强调和行内码映成元素，原始 HTML 保持字面
    if 种=='strong':
        return {'type':'element','tag':'strong','key':键,'children':渲染子节点(子,上下文)}
    if 种=='emphasis':
        return {'type':'element','tag':'em','key':键,'children':渲染子节点(子,上下文)}
    if 种=='delete':
        return {'type':'element','tag':'del','key':键,'children':渲染子节点(子,上下文)}
    if 种=='inlineCode':
        return 渲染行内码(节点,键,上下文)
    if 种=='html':#原始 HTML 当字面
        return 节点.get('value')
    #围栏和数学交给各自的渲染
    if 种=='code':
        return 渲染代码(节点,键,上下文)
    if 种=='math':
        值=节点.get('value')
        值='' if 值 is None else 值
        return {'type':'fragment','key':键,'children':渲染TeX到树(值,True)}
    if 种=='inlineMath':
        值=节点.get('value')
        值='' if 值 is None else 值
        return {'type':'fragment','key':键,'children':渲染TeX到树(值,False)}
    #列表和表交给专门渲染
    if 种=='list':
        return 渲染列表(节点,键,上下文)
    if 种=='listItem':#单项（手建树）
        return 渲染列表项(节点,列表项松散(节点),键,上下文)
    if 种=='table':
        return 渲染表(节点,键,上下文)
    #链接和图片走白名单，脚注只出序号
    if 种=='link':
        址=节点.get('url')
        址='' if 址 is None else 址
        return 渲染锚(址,渲染子节点(子,dict(上下文,inLink=True)),键)
    if 种=='linkReference':
        return 渲染链接引用(节点,键,上下文)
    if 种=='image':
        址=节点.get('url')
        址='' if 址 is None else 址
        替=节点.get('alt')
        替='' if 替 is None else 替
        return 渲染图(址,替,键)
    if 种=='imageReference':
        return 渲染图引用(节点,键,上下文)
    if 种=='footnoteReference':
        return 渲染脚注引用(节点,键,上下文)
    if 种 in ('definition','footnoteDefinition'):#定义别处渲染
        return None
    return None

def 渲染行内码(节点,键,上下文):
    '换行变空格；整段 HTTP(S) 可链；文件提及按钮'
    原=节点.get('value')
    原='' if 原 is None else 原
    值=re.sub(r'\r?\n|\r',' ',原,count=0)#换行→空格；全部替换
    链=行内代码Http地址(值)
    if 链 is not None:
        return {'type':'element','tag':'code','key':键,'children':[渲染安全链(链,[值],'link')]}
    提及=None
    if not 上下文.get('inLink'):
        面=上下文.get('fileMentions')
        解析=面.get('resolve') if 面 is not None else None
        if 解析 is not None:#有；上游 resolve 为函数
            提及=解析(值)
    if 提及 is not None:
        return {'type':'element','tag':'code','key':键,'children':[{
            'type':'element','tag':'button','props':{
                'type':'button','class':'fileMention',
                'title':提及.get('title'),
                'ariaLabel':提及.get('label'),#aria；camel 让桥转成 aria-label
                '被点击时':提及.get('open'),
            },'children':[值],
        }]}
    return {'type':'element','tag':'code','key':键,'children':[值]}

def 渲染代码(节点,键,上下文):
    '空围栏保留 pre/code；math 定稿走 TeX；其余交给代码块组件'
    语言=节点.get('lang')
    值=节点.get('value')
    值='' if 值 is None else 值
    if 值=='':
        类=None if 语言 is None else 'language-'+str(语言)
        return {'type':'element','tag':'pre','key':键,'children':[{'type':'element','tag':'code','props':{'class':类}}]}
    语=None
    if 语言 is not None:
        命=re.match(r'^[\w-]+',str(语言),re.ASCII)#截断；\w 对齐 JS ASCII
        语=命.group(0) if 命 is not None else None
    流式=上下文.get('streaming',False)
    if 流式 is False and 语=='math':
        return {'type':'fragment','key':键,'children':渲染TeX到树(值+'\n',True)}
    复制文字=上下文.get('codeLabels')
    复制文字={} if 复制文字 is None else 复制文字
    复制标=复制文字.get('copyLabel')
    已复制标=复制文字.get('copiedLabel')
    属性={
        'code':值+'\n',#正文带终止换行
        'lang':None if 流式 else 语,#流式不标语言
        'copyLabel':复制标,
        'copiedLabel':已复制标,
    }
    return {'type':'widget','widget':'代码块','key':键,'props':属性}#描述时再调组件函数

def 列表松散(列表):
    '自身或任一项 spread'
    if 列表.get('spread'):
        return True
    子=列表.get('children')
    子=[] if 子 is None else 子
    return any(列表项松散(项) for 项 in 子)

def 列表项松散(项):
    'spread 或子多于一'
    展=项.get('spread')
    if 展 is not None:
        return 展
    子=项.get('children')
    子=[] if 子 is None else 子
    return len(子)>1

def 渲染列表(节点,键,上下文):
    '任务列表加 contains-task-list'
    松=列表松散(节点)
    属性={}
    起=节点.get('start')
    if isinstance(起,(int,float)) and not isinstance(起,bool) and 起!=1:
        属性['start']=int(起)
    子=节点.get('children')
    子=[] if 子 is None else 子
    if any(isinstance(项.get('checked'),bool) for 项 in 子):
        属性['class']='contains-task-list'
    有序=节点.get('ordered',False)
    标签='ol' if 有序 else 'ul'
    项视=[渲染列表项(项,松,下标,上下文) for 下标,项 in enumerate(子)]
    return {'type':'element','tag':标签,'key':键,'props':属性,'children':项视}

def 渲染块条目(块列表,上下文):
    '供列表项/脚注体拆段'
    条=[]
    序列=块列表 if 块列表 is not None else []
    for 下标,块 in enumerate(序列):
        if 块.get('type')=='paragraph':
            子=块.get('children')
            条.append({'paragraph':渲染子节点(子,上下文)})
        else:
            元=渲染节点(块,下标,上下文)
            if 元 is not None:
                条.append({'element':元})
    return 条

def 渲染列表项(项,松散,键,上下文):
    '紧段解包；任务项前缀 checkbox'
    子=项.get('children')
    条=渲染块条目(子,上下文)
    勾选=项.get('checked')
    任务=isinstance(勾选,bool)
    if 任务:
        勾={'type':'element','tag':'input','key':'task-checkbox','props':{'type':'checkbox','checked':勾选,'disabled':True}}
        if len(条)>0 and 'paragraph' in 条[0]:
            段=条[0]['paragraph']
            条[0]['paragraph']=([勾,' ']+段) if len(段)>0 else [勾]
        else:
            条.insert(0,{'paragraph':[勾]})
    片=[]
    for 下标,入 in enumerate(条):
        是段='paragraph' in 入
        if 松散 or 下标!=0 or 是段 is False:
            片.append('\n')
        if 是段 is False:
            片.append(入['element'])
        elif 松散:
            片.append({'type':'element','tag':'p','key':'p-'+str(下标),'children':入['paragraph']})
        else:
            片.append({'type':'fragment','key':'p-'+str(下标),'children':入['paragraph']})
    尾=条[-1] if len(条)>0 else None
    if 尾 is not None and (松散 or 'paragraph' not in 尾):
        片.append('\n')
    类='task-list-item' if 任务 else None
    return {'type':'element','tag':'li','key':键,'props':{'class':类} if 类 is not None else {},'children':片}

def 渲染表(节点,键,上下文):
    '首行 thead，其余 tbody'
    对齐=节点.get('align')
    行列表=节点.get('children')
    行列表=[] if 行列表 is None else 行列表
    头=行列表[0] if len(行列表)>0 else None
    体=行列表[1:] if len(行列表)>1 else []
    子=[]
    if 头 is not None:
        子.append({'type':'element','tag':'thead','children':[渲染表行(头,'th',对齐,0,上下文)]})
    if len(体)>0:
        子.append({'type':'element','tag':'tbody','children':[渲染表行(行,'td',对齐,下标+1,上下文) for 下标,行 in enumerate(体)]})
    return {'type':'element','tag':'div','key':键,'props':{'class':'tableScroll'},'children':[{'type':'element','tag':'table','children':子}]}

def 渲染表行(行,格标,对齐,键,上下文):
    '有对齐时按列数补/截'
    格列表=行.get('children')
    格列表=[] if 格列表 is None else 格列表
    长=len(格列表) if 对齐 is None else len(对齐)
    胞=[]
    for 下标 in range(长):
        格=格列表[下标] if 下标<len(格列表) else None
        齐=对齐[下标] if 对齐 is not None and 下标<len(对齐) else None
        样式={'文本对齐':齐} if 齐 is not None else None
        子=渲染子节点(格.get('children'),上下文) if 格 is not None else []
        胞.append({'type':'element','tag':格标,'key':下标,'props':{'style':样式} if 样式 is not None else {},'children':子})
    return {'type':'element','tag':'tr','key':键,'children':胞}

def 渲染链接引用(节点,键,上下文):
    '无定义回退括号源文'
    原=节点.get('identifier')
    原='' if 原 is None else 原
    定义=上下文['targets']['definitions'].get(str(原).upper())
    子=节点.get('children')
    if 定义 is None:
        return {'type':'fragment','key':键,'children':['[']+渲染子节点(子,上下文)+[引用后缀(节点)]}
    址=定义.get('url')
    址='' if 址 is None else 址
    return 渲染锚(址,渲染子节点(子,dict(上下文,inLink=True)),键)

def 渲染图引用(节点,键,上下文):
    '无定义回退 markdown 源文'
    原=节点.get('identifier')
    原='' if 原 is None else 原
    定义=上下文['targets']['definitions'].get(str(原).upper())
    替=节点.get('alt')
    替='' if 替 is None else 替
    if 定义 is None:
        return '!['+str(替)+引用后缀(节点)
    址=定义.get('url')
    址='' if 址 is None else 址
    return 渲染图(址,替,键)

def 渲染脚注引用(节点,键,上下文):
    '上标序号；页内锚不过白名单'
    原=节点.get('identifier')
    原='' if 原 is None else 原
    标识=str(原).upper()
    已见=上下文['footnoteCounts'].get(标识)
    if 已见 is None:
        上下文['footnoteOrder'].append(标识)
    次=已见 if 已见 is not None else 0#?? 0
    上下文['footnoteCounts'][标识]=次+1
    号=上下文['footnoteOrder'].index(标识)+1#1-based
    return {'type':'element','tag':'sup','key':键,'children':[str(号)]}

def 渲染脚注区(上下文):
    '按首次引用序；无定义则跳过；全空则 None'
    序=上下文.get('footnoteOrder')
    序=[] if 序 is None else 序
    项列表=[]
    for 标识 in 序:
        脚注表=上下文['targets']['footnotes']
        定义=脚注表.get(标识)
        if 定义 is None:
            continue
        次=上下文['footnoteCounts'].get(标识,0)
        回=[]
        for 参 in range(1,次+1):
            if len(回)>0:
                回.append(' ')
            回.append('↩')
            if 参>1:#二次起带上标
                回.append({'type':'element','tag':'sup','key':'re-'+str(参),'children':[str(参)]})
        #回指挂在尾段上，没有尾段就接到块末
        子=定义.get('children')
        条=渲染块条目(子,上下文)
        尾=条[-1] if len(条)>0 else None
        体=[]
        for 下标,入 in enumerate(条):
            if 'paragraph' in 入:
                段子=list(入['paragraph'])
                if 入 is 尾:#尾段挂回指；身份 is
                    段子.extend([' ']+回)
                体.append({'type':'element','tag':'p','key':'p-'+str(下标),'children':段子})
            else:
                体.append(入['element'])
        if 尾 is None or 'paragraph' not in 尾:
            体.extend(回)
        项列表.append({'type':'element','tag':'li','key':标识,'props':{'id':'user-content-fn-'+归一化URI(标识.lower())},'children':包块子节点(体,True)})
    if len(项列表)==0:
        return None
    return {'type':'element','tag':'section','key':'footnotes','props':{'data-footnotes':'true','class':'footnotes'},'children':[
        {'type':'element','tag':'h2','props':{'id':'footnote-label','class':'sr-only'},'children':['脚注']},#隐藏标题
        {'type':'element','tag':'ol','children':项列表},
    ]}
