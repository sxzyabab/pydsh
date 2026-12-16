from ..支撑.复制代码 import 压缩中断错误#压缩打断标记
from ..支撑.轨迹记录 import 轨迹记录身份
from ..支撑.轨迹预览 import 轨迹预览文本#单行预览
from ..节点定义.代码程序 import 代码程序,编程工具调用名#PTC

__all__=[
    '请求键','请求身份','展平记录','过滤记录','段落标签',
    '索引请求边界','索引请求编号','索引边界游程','摘要轮次',
    '折叠轮次记录','摘要助手工具','折叠助手记录','记录状态','状态标签',
    '请求错误说明','仅工具调用','记录展示说明','记录结果说明',
    '工具说明部件','详情标签','钳制详情宽','默认工具请求宽','格式化时长毫秒',
]

底部跟随阈值=2
更早加载阈值=48
虚拟化阈值=100
详情最小宽=320
详情最大宽=720
表最小宽=280
详情缩放步长=16
工具请求占比=0.58
工具请求最小宽=180
工具请求最大宽=480
默认工具请求占比=0.36
默认工具请求偏移=56
种类名={
    'system':'系统','user':'用户','context':'上下文','compacted':'已压缩',
    'message':'助手','tool':'工具','subtool':'子工具',
}
种类类={
    'system':'systemNeutral','user':'user','context':'contextGreen','compacted':'compacted',
    'message':'assistantVioletBright','tool':'toolAmber','subtool':'subtoolAmber',
}
系统提示标签=({'id':'system-prompt','label':'系统提示词'},{'id':'tools','label':'工具'})
系统更新标签=({'id':'diff','label':'差异'},)+系统提示标签
请求标签=({'id':'overview','label':'概述'},{'id':'options','label':'选项'},{'id':'usage','label':'用量'},{'id':'timing','label':'计时'})
文标签={'code':{'copyLabel':'复制','copiedLabel':'复制成功'},'footnotes':'脚注'}

def 请求键(回合,组名):
    '轮次和组名合成键'
    return str(回合)+'\u0000'+str(组名)

def 请求身份(请求):
    '压缩用序号，助手用回合和步'
    if 请求.get('purpose')=='compaction':
        return 'compaction\u0000'+str(请求.get('seq'))
    return 'assistant\u0000'+str(请求.get('turn'))+'\u0000'+str(请求.get('step'))

def 展平记录(轮次列表):
    '按展示顺序展平轮次组'
    记录=[]
    for 段,轮次 in enumerate(轮次列表 or []):
        段内第一=True
        本段=[]
        for 组 in 轮次.get('groups') or []:
            for 位,格 in enumerate(组.get('cells') or []):
                轮次开始=段内第一 and not 格.get('requestOnly') and 格.get('kind')!='system' and (格.get('kind')!='compacted' or 轮次.get('turn') is None)
                if 轮次开始:
                    段内第一=False
                本段.append({
                    'turn':轮次.get('turn'),
                    'section':段,
                    'group':组.get('title'),
                    'groupStart':位==0,
                    'turnStart':轮次开始,
                    'cell':格,
                    'turnEnd':False,
                })
        if len(本段)>0:
            本段[-1]['turnEnd']=True
        记录.extend(本段)
    return 记录

def 过滤记录(记录列表,命中):
    '只保留匹配下标，并重算组、轮边界'
    留下=[]
    for 记录 in 记录列表:
        if 记录['cell'].get('requestOnly') or 记录['cell'].get('index') not in 命中:
            continue
        拷贝=dict(记录)
        拷贝['groupStart']=False
        拷贝['turnStart']=False
        拷贝['turnEnd']=False
        留下.append(拷贝)
    已开始=set()
    for 位,记录 in enumerate(留下):
        上一=留下[位-1] if 位>0 else None
        下一=留下[位+1] if 位+1<len(留下) else None
        记录['groupStart']=上一 is None or 上一['section']!=记录['section'] or 上一['group']!=记录['group']
        记录['turnStart']=记录['section'] not in 已开始 and 记录['cell'].get('kind')!='system' and (记录['cell'].get('kind')!='compacted' or 记录['turn'] is None)
        if 记录['turnStart']:
            已开始.add(记录['section'])
        记录['turnEnd']=下一 is None or 下一['section']!=记录['section']
    return 留下

def 段落标签(回合):
    '轮次或轮间'
    if 回合 is None:
        return '轮次之间'
    return '第 '+str(回合)+' 轮'

def 索引请求边界(记录列表,请求组):
    '每个请求组第一条可见边界'
    边界={}
    for 记录 in 记录列表:
        键=请求键(记录['turn'],记录['group'])
        if 键 not in 请求组 or 键 in 边界:
            continue
        if 记录['cell'].get('kind') in ('user','context'):
            continue
        边界[键]=记录['cell'].get('index')
    return 边界

def 索引请求编号(会话编号):
    '组键到编号'
    编号={}
    for 请求 in 会话编号 or []:
        编号[请求键(请求.get('turn'),请求.get('group'))]=请求.get('number')
    return 编号

def 索引边界游程(记录列表,请求组):
    '连续请求分隔符的偏移'
    偏移={}
    游程=0
    for 记录 in 记录列表:
        if 记录['cell'].get('requestOnly'):
            偏移[记录['cell'].get('index')]=游程
            游程+=1
            continue
        if 游程>0 and 记录.get('groupStart') and 请求键(记录['turn'],记录['group']) in 请求组:
            偏移[记录['cell'].get('index')]=游程
        游程=0
    return 偏移

def 摘要轮次(记录列表,请求组):
    '步数和工具调用'
    步=set()
    for 记录 in 记录列表:
        键=请求键(记录['turn'],记录['group'])
        if 键 in 请求组:
            步.add(键)
    调用=sum(1 for 记录 in 记录列表 if 记录['cell'].get('kind') in ('tool','subtool'))
    return str(len(步))+' 个步骤 · '+str(调用)+' 个工具调用'

def 折叠轮次记录(记录列表,收起轮次,请求组):
    '折叠轮次内容为摘要行'
    #先按轮次把记录归堆
    按轮={}
    for 记录 in 记录列表:
        if 记录['turn'] is None:
            continue
        按轮.setdefault(记录['turn'],[]).append(记录)

    #收起的轮次只留头一行，并在后面补摘要
    输出=[]
    for 记录 in 记录列表:
        if 记录['turn'] is None or 记录['turn'] not in 收起轮次:
            输出.append(记录)
            continue
        本轮=按轮.get(记录['turn']) or [记录]
        if 记录['cell'].get('requestOnly') or 记录['cell'].get('kind')=='system':
            输出.append(记录)
            continue
        内容=[项 for 项 in 本轮 if not 项['cell'].get('requestOnly') and 项['cell'].get('kind')!='system']
        if len(内容)<=1 or 记录['cell'].get('index')!=内容[0]['cell'].get('index'):
            if len(内容)<=1:
                输出.append(记录)
            continue
        头=dict(记录)
        头['turnEnd']=False
        摘要=dict(记录)
        摘要['groupStart']=False
        摘要['turnStart']=False
        摘要['turnEnd']=True
        摘要['collapsedSummary']=摘要轮次(内容[1:],请求组)
        摘要['collapsedSummaryKind']='turn'
        输出.append(头)
        输出.append(摘要)
    return 输出

def 摘要助手工具(记录列表):
    '工具调用数和名字'
    名称=[]
    for 记录 in 记录列表:
        文本=记录['cell'].get('text') or ''
        位=文本.find(' · ')
        名=文本 if 位==-1 else 文本[:位]
        if 名!='' and 名 not in 名称:
            名称.append(名)
    摘要=str(len(记录列表))+' 个工具调用'
    if len(名称)>0:
        return 摘要+' · '+', '.join(名称)
    return 摘要

def 折叠助手记录(记录列表,收起助手):
    '折叠助手下的工具调用'
    #顺着记录走，没被收起的助手原样留下
    输出=[]
    位=0
    while 位<len(记录列表):
        记录=记录列表[位]
        输出.append(记录)
        if 记录['cell'].get('kind')!='message' or 轨迹记录身份(记录['cell']) not in 收起助手:
            位+=1
            continue
        #把紧跟着的工具调用收成一段
        调用=[]
        下=位+1
        while 下<len(记录列表):
            候选=记录列表[下]
            if 候选.get('collapsedSummary') is not None or 候选['cell'].get('kind') not in ('tool','subtool'):
                break
            调用.append(候选)
            下+=1
        if len(调用)==0:
            位+=1
            continue
        #助手行不再标轮末，后面补一条工具摘要
        输出[-1]=dict(记录)
        输出[-1]['turnEnd']=False
        摘要=dict(记录)
        摘要['groupStart']=False
        摘要['turnStart']=False
        摘要['turnEnd']=调用[-1].get('turnEnd') or False
        摘要['collapsedSummary']=摘要助手工具(调用)
        摘要['collapsedSummaryKind']='assistant'
        输出.append(摘要)
        位=下
    return 输出

def 记录状态(记录):
    '记录运行态'
    格=记录['cell']
    if 格.get('isError'):
        return 'error'
    if 格.get('kind')=='compacted' and 格.get('timeSeconds') is None:
        return 'running'
    指标=格.get('assistantMetrics')
    if isinstance(指标,dict) and 指标.get('completedTime') is None and 'completedTime' in 指标:
        return 'running'
    if 格.get('kind') in ('tool','subtool') and 格.get('outputDetail') is None:
        return 'running'
    return 'complete'

def 状态标签(状态):
    '状态的中文'
    if 状态=='error':
        return '失败'
    if 状态=='running':
        return '等待中'
    return '已完成'

def 请求错误说明(请求):
    '认证失败和压缩打断换成中文，其余用记录原文'
    if 请求.get('errorCode')=='AUTH':
        return 'API 密钥无效'
    if 请求.get('error')==压缩中断错误:
        return '上下文压缩在完成前被中断。'
    return 请求.get('error')

def 仅工具调用(格):
    '助手只有工具调用占位'
    return 格.get('kind')=='message' and not 格.get('outputDetail') and not 格.get('thinkingDetail') and 格.get('text')=='仅工具调用'

def 记录展示说明(格):
    '列表主说明'
    if 仅工具调用(格):
        return ''
    程序=代码程序(格)
    if 程序 is not None:
        return 编程工具调用名+' · '+(' '.join(程序['description'].split()))
    if 格.get('previewMarkdown') is not None:
        预览=轨迹预览文本(格['previewMarkdown'])
        if 格.get('text')=='':
            return 预览
        if 预览=='':
            return 格.get('text') or ''
        return (格.get('text') or '')+' · '+预览
    if 格.get('text'):
        return 格['text']
    if 格.get('kind') in ('user','context'):
        原文=格.get('inputDetail')
    elif 格.get('kind')=='message':
        原文=格.get('outputDetail') if 格.get('outputDetail') is not None else 格.get('thinkingDetail')
    else:
        原文=None
    if 原文 is None:
        return ''
    return 轨迹预览文本(原文)

def 记录结果说明(格):
    '结果预览'
    if 格.get('resultPreviewMarkdown') is None:
        return 格.get('result')
    return 轨迹预览文本(格['resultPreviewMarkdown'])

def 工具说明部件(格,文本):
    '拆工具名和参数'
    if 格.get('kind') not in ('tool','subtool'):
        return None
    位=文本.find(' · ')
    部件={'program':格.get('toolName')==编程工具调用名,'name':文本 if 位==-1 else 文本[:位]}
    if 位!=-1:
        部件['args']=文本[位+3:]
    return 部件

def 详情标签(记录):
    '按记录种类给出标签页'
    格=记录['cell']
    if 格.get('kind')=='system':
        if 格.get('promptDetail') is None and 格.get('systemPromptDetail') is not None:
            return [项 for 项 in 系统提示标签 if 项['id']=='system-prompt']
        if 格.get('previousPromptDetail') is None:
            return list(系统提示标签)
        return list(系统更新标签)
    if 格.get('kind')=='compacted':
        return [{'id':'overview','label':'概述'},{'id':'raw','label':'原始输出'}]
    if 格.get('kind') in ('user','context','message'):
        标签=[{'id':'overview','label':'概述'},{'id':'rendered','label':'预览'},{'id':'raw','label':'原始内容'}]
        if 格.get('messageSource') is not None:
            标签.append({'id':'source','label':'来源'})
        return 标签
    标签=[{'id':'overview','label':'概述'}]
    if 格.get('inputDetail'):
        标签.append({'id':'input','label':'代码' if 代码程序(格) is not None else '参数'})
    if 格.get('outputDetail') or 代码程序(格) is not None:
        标签.append({'id':'output','label':'结果'})
    标签.append({'id':'schema','label':'结构'})
    标签.append({'id':'timing','label':'计时'})
    return 标签

def 钳制详情宽(宽度,分栏宽):
    '把详情宽钳在分栏可用区间'
    最大=max(详情最小宽,min(详情最大宽,分栏宽-表最小宽))
    return round(min(max(宽度,详情最小宽),最大))

def 默认工具请求宽(分栏宽):
    '按默认占比推导工具请求栏宽'
    return min(max(分栏宽*默认工具请求占比-默认工具请求偏移,工具请求最小宽),工具请求最大宽)

def 格式化时长毫秒(毫秒):
    '不足一秒用毫秒，否则用秒'
    if 毫秒<1000:
        return str(round(毫秒))+' 毫秒'
    小数=2 if 毫秒<10000 else 1
    return format(毫秒/1000,'.'+str(小数)+'f')+' 秒'
