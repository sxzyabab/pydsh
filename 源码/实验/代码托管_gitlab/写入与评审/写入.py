'向合并请求讨论与草稿笔记写入'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import hashlib,json
lazy from ...代码托管 import 托管失败,托管要登录,托管已变,托管未定,托管被拒,托管失败工具
lazy from ..读取.差异 import 差异工具
lazy from ..读取.位置 import 位置工具
lazy from ..支撑.网址 import 网址工具
lazy from .评审 import 草稿评审标识,评审工具
if 仅类型检查:
    from ..提供方与接口.接口 import gitlab接口

__all__=['写入工具']

评审状态表={'comment':'reviewed','request-changes':'requested_changes','approve':None}

class 写入工具:
    '评审写入失败收成结果，以及发布与待发草稿'

    @staticmethod
    def 拒绝(失败:托管失败)->dict:
        '写入失败收成评审结果。未认证在这条结果上记成确定拒绝'
        if isinstance(失败,托管要登录):
            失败=托管被拒(失败.消息)
        return 托管失败工具.成结果(失败)

    @staticmethod
    def 完成(写出:dict)->dict:
        '写出成功则 ok，否则收成拒绝'
        return {'ok':True} if 写出['ok'] else 写入工具.拒绝(写出['failure'])

    @staticmethod
    def 发布(写入器:写入器,事件:str,正文:str)->dict:
        '把待发草稿按事件发布'
        状态=评审状态表.get(事件)
        体={}
        if 正文.strip():
            体['note']=正文
        if 状态 is not None:
            体['reviewer_state']=状态
        return 写入器.发送('POST','/draft_notes/bulk_publish',体)

    @staticmethod
    def 待发草稿(写入器:写入器,评审:object)->list|dict:
        '当前登录用户的待发草稿编号；对不上就失败'
        if 评审!=草稿评审标识:
            return 托管失败工具.成结果(托管被拒('待发评审 '+评审+' 已不再是当前登录用户的待发评审'))
        草稿=写入器.草稿表()
        if isinstance(草稿,dict) and 'ok' in 草稿:
            return 草稿
        if len(草稿)==0:
            return 托管失败工具.成结果(托管被拒('待发评审 '+评审+' 已不再是当前登录用户的待发评审'))
        return 草稿


class 写入器:
    '一次合并请求上的写入'
    def __init__(自身,接口:gitlab接口,引用:dict,文件表:可调用,信号:object=None):
        自身.接口=接口
        自身.引用=引用
        自身.文件表=文件表
        自身.信号=信号

    def 版本(自身,头提交:str)->dict:
        版本=差异工具.最新版本(自身.接口,自身.引用,头提交,自身.信号)
        if isinstance(版本,托管失败):
            if isinstance(版本,托管已变):
                return 托管失败工具.成结果(版本)
            return 托管失败工具.成结果(托管被拒(版本.消息))
        return 版本

    def 发送(自身,方法:str,路径:str,体:dict|None=None)->dict:
        参数=['-X',方法,网址工具.合并请求路径(自身.引用)+路径]
        if 体 is None:
            return 自身.接口.写入(自身.引用['repository']['host'],参数,自身.信号)
        return 自身.接口.写入(
            自身.引用['repository']['host'],
            [*参数,'--input','-','-H','Content-Type: application/json'],
            自身.信号,
            json.dumps(体,ensure_ascii=False,separators=(',',':')),
        )

    def 草稿表(自身)->list|dict:
        读=自身.接口.rest(自身.引用['repository']['host'],网址工具.合并请求路径(自身.引用)+'/draft_notes',自身.信号)
        if not 读['ok']:
            return 托管失败工具.成结果(托管被拒(读['failure'].消息))
        if not isinstance(读['body'],list):
            return 托管失败工具.成结果(托管被拒('GitLab 对草稿备注读取的响应不符合预期'))
        结果=[]
        for 项 in 读['body']:
            if isinstance(项,dict) and isinstance(项.get('id'),int):
                结果.append(项['id'])
        return 结果

    def 位(自身,版本:dict,评论:dict)->dict:
        文件=自身.文件表(版本['id'])
        if 文件 is None:
            return 托管失败工具.成结果(托管被拒('GitLab 没有列出该合并请求的已改文件'))
        文件项=文件.get(评论['path'])
        if 文件项 is None:
            return 托管失败工具.成结果(托管被拒('合并请求 '+str(自身.引用['number'])+' 没有改动 '+评论['path']+' 的行'))
        版本位={'base':版本['base_commit_sha'],'start':版本['start_commit_sha'],'head':版本['head_commit_sha']}
        摘要=hashlib.sha1(文件项['newPath'].encode('utf-8')).hexdigest()
        终点=位置工具.找行(文件项['diff'],评论['side'],评论['endLine'],摘要)
        if 评论['startLine']==评论['endLine']:
            起点=终点
        else:
            起点=位置工具.找行(文件项['diff'],评论['side'],评论['startLine'],摘要)
        if 终点 is None or 起点 is None:
            位置=None
        else:
            位置={
                'position_type':'text',
                'base_sha':版本位['base'],
                'start_sha':版本位['start'],
                'head_sha':版本位['head'],
                'old_path':文件项['oldPath'],
                'new_path':文件项['newPath'],
                'old_line':终点['old_line'],
                'new_line':终点['new_line'],
            }
            if 评论['startLine']!=评论['endLine']:
                位置['line_range']={'start':起点,'end':终点}
        if 位置 is None:
            return 托管失败工具.成结果(托管被拒(
                '合并请求 '+str(自身.引用['number'])+' 没有改动这些行 '
                +str(评论['startLine'])+'-'+str(评论['endLine'])+' of '+评论['path']+' on that side'
            ))
        return {'position':位置}

    def 批准(自身,头提交:str)->dict|None:
        读=自身.接口.rest(自身.引用['repository']['host'],网址工具.合并请求路径(自身.引用)+'/approvals',自身.信号)
        if not 读['ok'] or not isinstance(读.get('body'),dict):
            消息=读['failure'].消息 if not 读['ok'] else 'GitLab 对批准读取的响应不符合预期'
            return 托管失败工具.成结果(托管被拒(消息))
        if 读['body'].get('user_has_approved'):
            return None
        写出=自身.发送('POST','/approve',{'sha':头提交})
        if 写出['ok']:
            return None
        if 写出.get('status')==409:
            return 托管失败工具.成结果(托管已变(写出['failure'].消息))
        return 写入工具.拒绝(写出['failure'])

    def 丢弃(自身,编号表:list)->list:
        留下=[]
        for 编号 in 编号表:
            if not 自身.发送('DELETE','/draft_notes/'+str(编号))['ok']:
                留下.append(编号)
        return 留下

    def 回滚(自身,失败:dict,编号表:list)->dict:
        留下=自身.丢弃(编号表)
        if len(留下)==0:
            return 失败
        return 托管失败工具.成结果(托管未定(
            失败['message']+'; 你在合并请求 '
            +str(自身.引用['number'])+' 上可能还留着 '+str(len(留下))+' 条待发评论，再次提交前请先查看'
        ))

    @staticmethod
    def 写入gitlab评审(接口:gitlab接口,文件表:可调用,引用:dict,写入:dict,信号:object=None)->dict:
        '讨论或草稿上的单次写入'
        #先对上当前差异版本，对不上就停
        器=写入器(接口,引用,文件表,信号)
        未知=托管失败工具.成结果(托管被拒('合并请求 '+str(引用['number'])+' 没有该 id 的讨论或备注'))
        版本=器.版本(写入['headSha'])
        if isinstance(版本,dict) and 版本.get('ok') is False:
            return 版本
        #回复、解决、改笔记或删笔记
        种类=写入['kind']
        if 种类=='reply':
            讨论=评审工具.讨论标识(写入['thread'])
            if 讨论 is None:
                return 未知
            if 写入.get('pending'):
                return 写入工具.完成(器.发送('POST','/draft_notes',{'note':写入['body'],'in_reply_to_discussion_id':讨论}))
            return 写入工具.完成(器.发送('POST','/discussions/'+讨论+'/notes',{'body':写入['body']}))
        if 种类=='resolve':
            讨论=评审工具.讨论标识(写入['thread'])
            if 讨论 is None:
                return 未知
            return 写入工具.完成(器.发送('PUT','/discussions/'+讨论,{'resolved':写入['resolved']}))
        if 种类=='edit-comment':
            笔记=评审工具.笔记标识(写入['comment'])
            if 笔记 is None:
                return 未知
            if 笔记['draft']:
                return 写入工具.完成(器.发送('PUT','/draft_notes/'+笔记['id'],{'note':写入['body']}))
            return 写入工具.完成(器.发送('PUT','/notes/'+笔记['id'],{'body':写入['body']}))
        if 种类=='delete-comment':
            笔记=评审工具.笔记标识(写入['comment'])
            if 笔记 is None:
                return 未知
            路径='/draft_notes/'+笔记['id'] if 笔记['draft'] else '/notes/'+笔记['id']
            return 写入工具.完成(器.发送('DELETE',路径))
        #草稿：加一条、整批评审，或丢掉
        if 种类=='add-pending':
            放好=器.位(版本,写入['comment'])
            if 'ok' in 放好:
                return 放好
            return 写入工具.完成(器.发送('POST','/draft_notes',{'note':写入['comment']['body'],'position':放好['position']}))
        if 种类=='submit-pending':
            草稿=写入工具.待发草稿(器,写入['review'])
            if isinstance(草稿,dict) and 'ok' in 草稿:
                return 草稿
            if 写入.get('event')=='approve':
                拒=器.批准(写入['headSha'])
                if 拒 is not None:
                    return 拒
            return 写入工具.完成(写入工具.发布(器,写入['event'],写入.get('body') or ''))
        if 种类=='discard-pending':
            草稿=写入工具.待发草稿(器,写入['review'])
            if isinstance(草稿,dict) and 'ok' in 草稿:
                return 草稿
            for 序号,编号 in enumerate(草稿):
                删=器.发送('DELETE','/draft_notes/'+str(编号))
                if not 删['ok']:
                    失败=写入工具.拒绝(删['failure'])
                    if 序号==0:
                        return 失败
                    失败['message']='GitLab 已删除 '+str(len(草稿))+' 条待发评论中的 '+str(序号)+' 条：'+失败['message']
                    return 失败
            return {'ok':True}
        raise ValueError('forge-gitlab：未知的评审写入种类 '+str(种类))

    @staticmethod
    def 提交gitlab评审(接口:gitlab接口,文件表:可调用,引用:dict,请求:dict,信号:object=None)->dict:
        '发表一条评论或一次完整评审'
        #单条评论直接开讨论
        器=写入器(接口,引用,文件表,信号)
        仓库=引用['repository']
        网址='https://'+仓库['host']+'/'+仓库['owner']+'/'+仓库['name']+'/-/merge_requests/'+str(引用['number'])
        版本=器.版本(请求['headSha'])
        if isinstance(版本,dict) and 版本.get('ok') is False:
            return 版本
        if 请求['kind']=='comment':
            放好=器.位(版本,请求['comment'])
            if 'ok' in 放好:
                return 放好
            开=器.发送('POST','/discussions',{'body':请求['comment']['body'],'position':放好['position']})
            if not 开['ok']:
                return 写入工具.拒绝(开['failure'])
            笔记号=None
            if isinstance(开.get('body'),dict) and isinstance(开['body'].get('notes'),list) and 开['body']['notes']:
                首=开['body']['notes'][0]
                if isinstance(首,dict) and isinstance(首.get('id'),int):
                    笔记号=首['id']
            return {'ok':True,'url':网址 if 笔记号 is None else 网址+'#note_'+str(笔记号)}
        #已有未发草稿就拒绝；先算好每条评论的行位
        已有=器.草稿表()
        if isinstance(已有,dict) and 'ok' in 已有:
            return 已有
        if len(已有)>0:
            return 托管失败工具.成结果(托管被拒('GitLab 上这个合并请求还有你的待发评论；请先提交或丢弃它们'))
        if 请求.get('event')=='comment' and len(请求.get('comments') or [])==0 and not (请求.get('body') or '').strip():
            return 托管失败工具.成结果(托管被拒('没有决定的评审需要一条评论或一段摘要'))
        位置表=[]
        for 评论 in 请求.get('comments') or []:
            放好=器.位(版本,评论)
            if 'ok' in 放好:
                return 放好
            位置表.append(放好['position'])
        #写成草稿再发布；写到一半失败就回滚
        已写=[]
        for 序号,评论 in enumerate(请求.get('comments') or []):
            草稿=器.发送('POST','/draft_notes',{'note':评论['body'],'position':位置表[序号]})
            编号=None
            if 草稿['ok'] and isinstance(草稿.get('body'),dict) and isinstance(草稿['body'].get('id'),int):
                编号=草稿['body']['id']
            if 编号 is None:
                失败=写入工具.拒绝(草稿['failure']) if not 草稿['ok'] else 托管失败工具.成结果(托管未定('GitLab 对草稿备注的响应不符合预期'))
                return 器.回滚(失败,已写)
            已写.append(编号)
        if 请求.get('event')=='approve':
            拒=器.批准(请求['headSha'])
            if 拒 is not None:
                return 器.回滚(拒,已写)
            if len(已写)==0 and not (请求.get('body') or '').strip():
                return {'ok':True,'url':网址}
        发布结果=写入工具.发布(器,请求['event'],请求.get('body') or '')
        if 发布结果['ok']:
            return {'ok':True,'url':网址}
        if isinstance(发布结果['failure'],托管未定):
            return 写入工具.拒绝(发布结果['failure'])
        失败=写入工具.拒绝(发布结果['failure'])
        草稿=器.草稿表()
        if not (isinstance(草稿,dict) and 'ok' in 草稿) and all(编号 in 草稿 for 编号 in 已写):
            return 器.回滚(失败,已写)
        return 托管失败工具.成结果(托管未定(
            失败['message']+'；GitLab 可能已经发表了这次评审的评论，再次提交前请先查看该合并请求'
        ))

