'把导出里的搜索、打开与文件片段变成会话事件里的工具调用和结果'
import hashlib,json
from ...web.工具_web import 格式化搜索输出,搜索元自值
from ...web.工具_web import 格式化抓取输出,抓取元自值

合成文件前缀='deepseek-chat-export:'
抓取输出字符=4000#导入的页面正文只是一句说明，沿用 web_fetch 格式化的字符上限

class 待定调用:
    '一次要写进种子的工具调用和它的结果'
    def __init__(自身,块,结果,是错误,元=None):
        '元缺席时工具结果不带 meta'
        自身.块=块
        自身.结果=结果
        自身.是错误=是错误
        自身.元=元

def 失败(码,消息):
    '一轮以这个错误结束'
    return {'kind':'error','error':{'code':码,'message':消息}}

def 合成文件引用(文件):
    '导出里没有字节的文件。标识由导出文件标识决定，同一份导出再导入还是这个引用'
    摘要=hashlib.sha256((合成文件前缀+文件.标识).encode('utf-8')).hexdigest()
    return {'attachmentId':'sha256:'+摘要,'name':文件显示名(文件.文件名),'bytes':文件.字节数}

def 文件显示名(名称):
    '去掉目录和控制字符。什么都不剩时用 file'
    斜杠=名称.rfind('/')
    反斜杠=名称.rfind('\\')
    叶=名称[max(斜杠,反斜杠)+1:]
    干净=[]
    for 字 in 叶:
        码=ord(字)
        if 码<32 or 码==127:
            continue
        干净.append(字)
    文本=''.join(干净).strip()
    if len(文本)==0:
        return 'file'
    return 文本

def 链接行(结果):
    'READ_LINK 记成 Markdown 链接。什么都没写的结果丢掉'
    行=[]
    for 项 in 结果:
        网址=非空(项.网址)
        标题=非空(项.标题)
        if 网址 is not None:
            文字=网址 if 标题 is None else 标题
            行.append('['+文字+']('+网址+')')
        elif 标题 is not None:
            行.append(标题)
    if len(行)==0:
        return None
    return '\n'.join(行)

def 工具结果(标识,调用):
    '工具结果指向同一步里的那次调用'
    return {
        'id':标识,
        'role':'tool',
        'content':调用.结果,
        'isError':调用.是错误,
        'source':{'kind':'tool','callId':调用.块['id']},
        'toolCallId':调用.块['id'],
    }

def 搜索调用(标识,片段):
    '失败的搜索记成错误。没有查询的未失败搜索不回放'
    查询=[]
    for 项 in 片段.查询:
        if len(项.strip())>0:
            查询.append(项)
    块={
        'type':'tool-call',
        'id':标识,
        'name':'web_search',
        'arguments':json.dumps({'queries':查询},ensure_ascii=False,separators=(',',':')),
    }
    if 片段.状态=='FAILED':
        return 待定调用(块,[{'type':'text','text':'错误：导出把这次搜索记成失败。'}],True)
    if len(查询)==0:
        return None
    来源=[]
    for 项 in 片段.结果:
        一条={'url':项.网址}
        标题=非空(项.标题)
        摘要=非空(项.摘要)
        发布=非空(项.发布于)
        if 标题 is not None:
            一条['title']=标题
        if 摘要 is not None:
            一条['snippet']=摘要
        if 发布 is not None:
            一条['publishedAt']=发布
        来源.append(一条)
    值={'sources':来源,'truncated':False}
    return 待定调用(块,[{'type':'text','text':格式化搜索输出(值)}],False,搜索元自值(值))

def 打开调用(标识,片段,网址):
    '打开成功时正文只有标题和一句导出里没有页面内容的说明'
    块={
        'type':'tool-call',
        'id':标识,
        'name':'web_fetch',
        'arguments':json.dumps({'url':网址},ensure_ascii=False,separators=(',',':')),
    }
    if 片段.状态!='FINISHED':
        return 待定调用(块,[{'type':'text','text':'错误：无法打开该页面。'}],True)
    标题=非空(片段.标题)
    说明='DeepSeek 聊天导出里没有包含页面内容。'
    正文=说明 if 标题 is None else 标题+'\n\n'+说明
    值={'url':网址,'statusCode':200,'truncated':False,'body':{'kind':'text','content':正文}}
    return 待定调用(
        块,
        [{'type':'text','text':格式化抓取输出(值,抓取输出字符)}],
        False,
        抓取元自值(值,抓取输出字符),
    )

def 非空(值):
    '空白字符串当成没有'
    if 值 is None:
        return None
    if len(值.strip())==0:
        return None
    return 值

def 四舍五入毫秒(秒):
    '正数按四舍五入换成毫秒'
    return int(秒*1000+0.5)
