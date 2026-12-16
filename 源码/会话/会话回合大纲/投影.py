'`turnOutline` 投影单元。草稿是尚未结束的这一轮回复预览；轮次条目里的 prompt 和 response 是截断后的导航文本'
from ...基础设施.通用工具 import utf8字节数
提示预览上限=50#导航卡片一行预算
回复预览上限=120#导航卡片至多三行预算
空大纲={'turns':[],'draft':''}#折叠初始状态
__all__=['轮次大纲投影定义','提示预览上限','回复预览上限']#仅中文公开名

def 生成预览(内容,上限):
    '空格拼接文本块、折叠空白，超出上限时以省略号结尾'
    文本=''
    未读完=False
    if 内容 is None:
        return ''
    for 内容块 in 内容:
        类型=内容块['type']
        if 类型!='text':
            continue
        if utf8字节数(文本)>=上限*2:
            未读完=True
            break
        原文=内容块['text'] if 'text' in 内容块 else ''
        裁剪=len(原文)>上限*2
        片段=原文[:上限*2] if 裁剪 else 原文
        文本=片段 if 文本=='' else 文本+' '+片段
        if 裁剪:
            未读完=True
            break
    归一=' '.join(文本.split())
    if len(归一)>上限-1:
        return 归一[:上限-1].rstrip()+'…'
    return 归一+'…' if 未读完 else 归一

def 生成轮次大纲初值(会话头=None):
    '折叠初始状态。会话头不参与初值'
    return {'turns':[],'draft':''}

def 应用轮次大纲(状态,事件):
    '纯折叠 turnOutline'
    类型=事件['type']
    数据=事件['data'] if 'data' in 事件 else {}
    序号=事件['seq'] if 'seq' in 事件 else 0
    轮次列表=list(状态['turns'] if 'turns' in 状态 else [])
    草稿=状态['draft'] if 'draft' in 状态 else ''

    #开轮时追加一条空导航；序号不前进就保持原状态
    if 类型=='turn/start':
        末条=轮次列表[-1] if len(轮次列表)>0 else None
        轮次号=数据['turn'] if 'turn' in 数据 else None
        if 末条 is not None and 轮次号 is not None and 轮次号<=末条['turn']:
            return 状态
        return {'turns':[*轮次列表,{'turn':轮次号,'seq':序号,'prompt':'','response':''}],'draft':''}

    #第一条用户消息写入提示预览，已有预览则不动
    if 类型=='user/message':
        来源=数据['source'] if 'source' in 数据 else {}
        if 来源['kind']!='user':
            return 状态
        末条=轮次列表[-1] if len(轮次列表)>0 else None
        if 末条 is None or ('prompt' in 末条 and 末条['prompt']!=''):
            return 状态
        提示=生成预览(数据['content'] if 'content' in 数据 else None,提示预览上限)
        if 提示=='':
            return 状态
        return {'turns':[*轮次列表[:-1],{**末条,'prompt':提示}],'draft':草稿}

    #助手消息只改开放轮次的草稿
    if 类型=='assistant/message':
        消息=数据['message'] if 'message' in 数据 else {}
        新草稿=生成预览(消息['content'] if 'content' in 消息 else None,回复预览上限)
        if 新草稿=='' or 新草稿==草稿:
            return 状态
        return {'turns':轮次列表,'draft':新草稿}

    #轮次结束时把草稿提交进条目，然后清掉草稿
    if 类型=='turn/end':
        if 草稿=='':
            return 状态
        末条=轮次列表[-1] if len(轮次列表)>0 else None
        if 末条 is None or ('response' in 末条 and 末条['response']==草稿):
            return {'turns':轮次列表,'draft':''}
        return {'turns':[*轮次列表[:-1],{**末条,'response':草稿}],'draft':''}
    return 状态

def 生成轮次大纲视图(状态):
    'wire 视图投影 turns 数组'
    return 状态['turns'] if 'turns' in 状态 else []

轮次大纲投影定义={
    'key':'turnOutline',
    'stateVersion':2,
    'stateSchema':None,#Python 侧不跑 zod
    'init':生成轮次大纲初值,
    'apply':应用轮次大纲,
    'wire':{'viewSchema':None,'view':生成轮次大纲视图},
}
