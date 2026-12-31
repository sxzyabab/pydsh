'无界面的作业名册与观察态。传输在客户端服务里，界面只读这份快照。渲染尾是界面保留的有界输出文本'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用

__all__=['客户端作业模型']

渲染尾上限=128*1024#渲染尾的 UTF-16 码元上限

class 客户端作业模型:
    '每个被监视会话一份名册，每条被观察作业一份有界输出'
    def __init__(自身,已变:可调用):
        '空快照，记下变更回调'
        自身._会话表行={}#会话 id → 作业行
        自身._观察态={}#作业 id → 视图与游标
        自身._已变=已变
        自身._快照缓存={'rows':{},'observed':{}}#未变时交回同一份
        自身._快照脏=False

    def 获取快照(自身)->dict:
        '身份稳定的当前快照。脏了才重造'
        if 自身._快照脏:
            #字典换新，行和视图仍是原对象
            表行={}
            for 标识,作业列表 in 自身._会话表行.items():
                表行[标识]=作业列表
            观察={}
            for 标识,状态 in 自身._观察态.items():
                观察[标识]=状态['view']
            自身._快照缓存={'rows':表行,'observed':观察}
            自身._快照脏=False
        return 自身._快照缓存

    def 替换表行(自身,会话标识:object,作业列表:list):
        '用整表替换一名册。空表去掉键，调用方读到的是没有这名册'
        会话键=str(会话标识)#键一律是字符串
        if len(作业列表)==0:
            if 会话键 not in 自身._会话表行:#本来就没有就不通知
                return
            del 自身._会话表行[会话键]
        else:
            自身._会话表行[会话键]=作业列表
        自身.变了()

    def 丢弃表行(自身,会话标识:object):
        '最后一名监视者离开，或名册流失败'
        if 自身._会话表行.pop(str(会话标识),None) is None:#本来就没有就不通知
            return
        自身.变了()

    def 获取游标(自身,标识:str)->int|None:
        '下一代观察的 from。没有观察过则为 None'
        状态=自身._观察态.get(str(标识))
        if 状态 is None:
            return None
        return 状态['cursor']#上次接受的 next

    def 观察已打开(自身,标识:str,帧:dict):
        '开口锚到达时安装或接上观察态。成功的锚替换掉锚前的失败视图'
        现存观察=自身._观察态.get(str(标识))
        原有文本='' if 现存观察 is None else 现存观察['view']['text']
        已有缺口=False if 现存观察 is None else 现存观察['view']['gapBefore']
        新过零=(现存观察 is None or 原有文本=='') and 帧['from']>0#空尾却不是从零开始
        缺口=已有缺口 or 帧['from']<帧['job']['output']['earliest'] or 新过零#头已被丢掉
        视图={'jobId':标识,'text':原有文本,'gapBefore':缺口,'streaming':True}
        自身._观察态[str(标识)]={'view':视图,'cursor':帧['from']}#游标停在开口的 from
        自身.变了()

    def 观察输出(自身,标识:str,帧:dict):
        '把一帧输出追加到有界渲染尾，并记下续读游标'
        状态=自身._观察态.get(str(标识))
        if 状态 is None:#锚还没到就丢掉
            return
        文本=状态['view']['text']
        for 输出块 in 帧['chunks']:
            文本=文本+输出块['text']
        缺口=状态['view']['gapBefore'] or 帧.get('lossy') is True#已有缺口，或这一帧标明有损
        if not 缺口:#还要看块上的缺口
            for 输出块 in 帧['chunks']:
                if 输出块.get('gapBefore') is True:
                    缺口=True
                    break
        #超出上限时从末尾裁，切在低位代理上就整对丢掉
        编码=文本.encode('utf-16-le')
        单元数=len(编码)//2
        if 单元数>渲染尾上限:
            切点=单元数-渲染尾上限
            单元=int.from_bytes(编码[切点*2:切点*2+2],'little')
            if 单元>=0xDC00 and 单元<=0xDFFF:
                切点=切点+1
            文本=编码[切点*2:].decode('utf-16-le')
            缺口=True
        状态['view']={**状态['view'],'text':文本,'gapBefore':缺口}
        状态['cursor']=帧['next']
        自身.变了()

    def 观察已结算(自身,标识:str):
        '终态帧到达后关掉直播。名册行上已经有结算投影'
        状态=自身._观察态.get(str(标识))
        if 状态 is None:
            return
        状态['view']={**状态['view'],'streaming':False}
        自身.变了()

    def 观察失败(自身,标识:str,错误:object):
        '记下观察流异常结束。锚前失败也留一条空视图，后来的锚会换掉它'
        状态=自身._观察态.get(str(标识))
        说明=str(错误)
        if 状态 is None:
            自身._观察态[str(标识)]={
                'view':{'jobId':标识,'text':'','gapBefore':False,'streaming':False,'error':说明},
                'cursor':None,#下次成功的锚不带 from
            }
            自身.变了()
            return
        状态['view']={**状态['view'],'streaming':False,'error':说明}#停在当前尾上
        自身.变了()

    def 观察已停止(自身,标识:str):
        '最后一名观察者离开'
        if str(标识) not in 自身._观察态:#本来就没有就不通知
            return
        del 自身._观察态[str(标识)]
        自身.变了()

    def 变了(自身):
        '标脏并通知宿主'
        自身._快照脏=True
        自身._已变()
