'浏览器里按页签留着的评审草稿，以及结果还没核对的那一次写入'
from __future__ import annotations
lazy import json
__all__=['空评审','空文件评审','评审队列','判断同一评审来源']

空文件评审={'threads':(),'locked':False,'error':None}
空评审={'comments':(),'records':(),'body':'','event':'comment','uncertain':None,'error':None}


def 判断同一评审来源(左侧:dict,右侧:dict)->bool:
    '同一个变更请求或同一个本地范围。旧 head 的记录仍算同一来源'
    if 左侧['kind']=='local':
        return 右侧['kind']=='local' and 左侧.get('scope')==右侧.get('scope')
    return 右侧['kind']=='change' and 左侧.get('url')==右侧.get('url')


def 判断评论完整(评论值:object)->bool:
    '冻结评论的字段还在'
    if not isinstance(评论值,dict):
        return False
    if not isinstance(评论值.get('path'),str) or not isinstance(评论值.get('body'),str):
        return False
    if 评论值.get('side') not in ('L','R'):
        return False
    起始行=评论值.get('startLine')
    结束行=评论值.get('endLine')
    return isinstance(起始行,int) and 起始行>=1 and isinstance(结束行,int) and 结束行>=1


def 读取草稿(存储键:str,窗口:object)->dict:
    '读这一页签的草稿。坏数据当成加载失败'
    try:
        原始=窗口.localStorage.getItem(存储键)
    except Exception:
        return {**空评审,'error':'load'}
    if 原始 is None:
        return dict(空评审)
    try:
        读到=json.loads(原始)
    except Exception:
        return {**空评审,'error':'load'}
    if not isinstance(读到,dict):
        return {**空评审,'error':'load'}
    return {
        'comments':tuple(读到.get('comments') or ()),
        'records':tuple(读到.get('records') or ()),
        'body':读到.get('body') if isinstance(读到.get('body'),str) else '',
        'event':读到.get('event') if 读到.get('event') in ('comment','approve','request-changes') else 'comment',
        'uncertain':读到.get('uncertain'),
        'error':None,
    }


class 评审队列:
    '一个页签的草稿和记录。页签关掉就清掉'
    def __init__(自身,存储键:str,窗口:object):
        '从浏览器存储读回。读失败就标 load'
        自身.存储键=存储键
        自身.窗口=窗口
        自身.已关=False
        自身.状态=读取草稿(存储键,窗口)
        自身.键表={}
        自身.下一键=0
        自身.文件={}

    def 快照(自身)->dict:
        '当前队列。编辑和存储失败之间保持同一份'
        return 自身.状态

    def 关闭(自身)->bool:
        '清掉这一页签的记录。存储删掉了才返回 True'
        自身.已关=True
        自身.状态=dict(空评审)
        自身.文件.clear()
        try:
            自身.窗口.localStorage.removeItem(自身.存储键)
        except Exception:
            return False
        return True

    def 状态文本(自身)->str:
        '周围差异订阅的摘要。改草稿正文不会改文件行'
        错误=自身.状态['error'] or ''
        待定='pending' if 自身.状态['uncertain'] is not None else 'idle'
        return str(len(自身.状态['comments']))+':'+str(len(自身.状态['records']))+':'+错误+':'+待定

    def 文件评论(自身,路径:str,来源:dict)->dict:
        '这一路径、这一来源上的行内记录'
        def 匹配(记录项:dict)->bool:
            '路径和来源都对'
            return 记录项['comment']['path']==路径 and 判断同一评审来源(记录项['source'],来源)

        #已发布记录在前，待提交评论接在后面
        线程=[]
        for 记录项 in 自身.状态['records']:
            if 匹配(记录项['selection']):
                记录副本=dict(记录项)
                记录副本['key']=自身._选择键(记录项['selection'])
                线程.append(记录副本)
        for 评论项 in 自身.状态['comments']:
            if 匹配(评论项):
                线程.append({'kind':'pending','selection':评论项,'key':自身._选择键(评论项)})

        #锁、错误和每条选择都没变就沿用上一份
        范围=来源.get('scope') if 来源['kind']=='local' else 来源.get('url')
        文件键=json.dumps([路径,来源['kind'],范围])
        先前=自身.文件.get(文件键)
        锁住=自身.状态['uncertain'] is not None
        if 先前 is not None and 先前['locked']==锁住 and 先前['error']==自身.状态['error'] and len(先前['threads'])==len(线程):
            一样=True
            下标=0
            while 下标<len(线程):
                下一项=线程[下标]
                旧线程=先前['threads'][下标]
                if 下一项['selection'] is not 旧线程['selection'] or 下一项['kind']!=旧线程['kind']:
                    一样=False
                    break
                下标=下标+1
            if 一样:
                return 先前

        #对不上就换一份新的
        文件评论值={'threads':tuple(线程),'locked':锁住,'error':自身.状态['error']}
        自身.文件[文件键]=文件评论值
        return 文件评论值

    def 记下引用(自身,选择:dict)->bool:
        '输入框已经收下的引用，留在原来的代码旁边'
        记录=list(自身.状态['records'])
        记录.append({'kind':'agent','selection':选择})
        下一=dict(自身.状态)
        下一['records']=tuple(记录)
        return 自身._保存(下一)

    def 已发布(自身,选择:dict,网址:str)->bool:
        '发布回执和评论一起写入'
        记录=list(自身.状态['records'])
        记录.append({'kind':'published','selection':选择,'url':网址})
        下一=dict(自身.状态)
        下一['uncertain']=None
        下一['records']=tuple(记录)
        return 自身._保存(下一)

    def 添加(自身,选择:dict)->bool:
        '结果还没核对时不再收新的变更请求评论'
        if 选择['source']['kind']!='change' or 自身.状态['uncertain'] is not None:
            return False
        评论=list(自身.状态['comments'])
        评论.append(选择)
        下一=dict(自身.状态)
        下一['comments']=tuple(评论)
        return 自身._保存(下一)

    def 编辑(自身,下标:int,正文:str|None)->bool:
        '改或删一条待提交评论。抓住的行不变'
        if 自身.状态['uncertain'] is not None:
            return False
        评论=[]
        位置=0
        for 评论项 in 自身.状态['comments']:
            if 位置!=下标:
                评论.append(评论项)
            elif 正文 is not None:
                下一=dict(评论项)
                评论体=dict(评论项['comment'])
                评论体['body']=正文
                下一['comment']=评论体
                自身.键表[id(下一)]=自身._选择键(评论项)
                评论.append(下一)
            位置=位置+1
        状态=dict(自身.状态)
        状态['comments']=tuple(评论)
        return 自身._保存(状态)

    def 编辑线程(自身,选择键:int,正文:str|None)->bool:
        '按行内记录的键改当前那条待提交评论'
        下标=0
        找到=-1
        for 评论项 in 自身.状态['comments']:
            if 自身._选择键(评论项)==选择键:
                找到=下标
                break
            下标=下标+1
        if 找到<0:
            return False
        return 自身.编辑(找到,正文)

    def 总结(自身,正文:str,事件:str)->bool:
        '保存待提交评审的总结和决定'
        if 自身.状态['uncertain'] is not None:
            return False
        下一=dict(自身.状态)
        下一['body']=正文
        下一['event']=事件
        return 自身._保存(下一)

    def 开始(自身,请求:dict)->bool:
        '发出去之前先把这次写入存下来'
        if 自身.状态['uncertain'] is not None:
            return False
        下一=dict(自身.状态)
        下一['uncertain']=请求
        return 自身._保存(下一)

    def 结束(自身,已提交:bool,网址:str|None=None)->bool:
        '结果已知，或用户核对之后，清掉这次未定写入'
        if not 已提交:
            下一=dict(自身.状态)
            下一['uncertain']=None
            return 自身._保存(下一)
        记录=list(自身.状态['records'])
        if 网址 is not None:
            for 评论项 in 自身.状态['comments']:
                记录.append({'kind':'published','selection':评论项,'url':网址})
        下一=dict(空评审)
        下一['records']=tuple(记录)
        return 自身._保存(下一)

    def _选择键(自身,选择:dict)->int:
        '这一条选择在这一页签里的数字身份'
        身份=id(选择)
        选择键=自身.键表.get(身份)
        if 选择键 is None:
            自身.下一键=自身.下一键+1
            选择键=自身.下一键
            自身.键表[身份]=选择键
        return 选择键

    def _保存(自身,状态:dict)->bool:
        '写入浏览器。失败则标 save，原来的字节不动'
        if 自身.已关 or 自身.状态.get('error')=='load':
            return False
        待写=dict(状态)
        待写.pop('error',None)
        try:
            自身.窗口.localStorage.setItem(自身.存储键,json.dumps(待写,ensure_ascii=False))
        except Exception:
            失败=dict(自身.状态)
            失败['error']='save'
            自身.状态=失败
            return False
        状态['error']=None
        自身.状态=状态
        return True
