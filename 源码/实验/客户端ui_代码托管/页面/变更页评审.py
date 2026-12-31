'变更页的错误提示和行内评审动作'
from __future__ import annotations
lazy from pywebbridge.元素 import div,span
lazy from ....客户端.ui_基础界面组件 import 按钮
lazy from .变更页公共 import 样式模块

__all__=[]


class 变更页评审:
    '错误提示、评论编写和提交草稿'
    def 错误描述(自身,目标:dict)->object:
        '错误句留下。太大时不给重试'
        子=[span({'data-dsh-css':样式模块,'class':''},自身.错误)]
        if 自身.错误!='变更太大，无法在这里显示':
            子.append(按钮('重试',变体='ghost',尺寸='sm',按下=自身.点击_刷新按钮))
        return div({'data-dsh-css':样式模块,'class':'notice'},*子)

    def 开评论(自身,目标:dict,评论:dict):
        '同一侧连续行才打开评论框'
        if 目标['source']['kind']=='local':
            来源={'kind':'local','scope':自身.范围}
        else:
            来源={'kind':'change','url':目标['source']['url'],'headSha':(自身.差异 or {}).get('headSha') or ''}
        自身.评论=评论
        自身.来源=来源
        自身.刷新()

    def 关评论(自身,事件:object|None=None):
        '不提交'
        自身.评论=None
        自身.刷新()

    def 关提交(自身,事件:object|None=None):
        '关闭不改队列'
        return None

    def 加入(自身,目标:dict,正文:str):
        '放进主输入框后留在代码旁边'
        if 自身.评论 is None:
            return
        选择={'source':自身.来源,'comment':dict(自身.评论)}
        选择['comment']['body']=正文
        if callable(自身.属性.get('addReviewToInput')) and 自身.属性['addReviewToInput'](选择):
            队列=自身.属性.get('reviewQueue')
            if callable(队列):
                队列({'id':自身.属性.get('address'),'signal':自身.属性.get('signal')}).记下引用(选择)
        自身.评论=None
        自身.刷新()

    def 发布(自身,目标:dict,正文:str):
        '立刻发布这一条评论'
        if 自身.评论 is None or 目标['source']['kind']!='change':
            return
        请求={'kind':'comment','headSha':自身.来源.get('headSha') or '','comment':{
            'path':自身.评论['path'],
            'side':自身.评论['side'],
            'startLine':自身.评论['startLine'],
            'endLine':自身.评论['endLine'],
            'body':正文,
        }}
        if callable(自身.属性.get('submitReview')):
            自身.属性['submitReview'](目标['source']['url'],请求)
        自身.评论=None
        自身.刷新()

    def 提交草稿(自身,目标:dict,队列:object,正文:str,决定:str):
        '先把请求存下来，再交给宿主'
        #待提交评论收成一条评审请求
        快照=队列.快照()
        评论=[]
        for 评论项 in 快照.get('comments') or ():
            评论体=评论项['comment']
            评论.append({
                'path':评论体['path'],
                'side':评论体['side'],
                'startLine':评论体['startLine'],
                'endLine':评论体['endLine'],
                'body':评论体['body'],
            })
        请求={
            'kind':'review',
            'headSha':(自身.差异 or {}).get('headSha') or '',
            'event':决定,
            'body':正文,
            'comments':评论,
        }
        #先记下这次写入；失败就撤回，成功再清掉
        if not 队列.开始(请求):
            return
        结果=自身.属性['submitReview'](目标['source']['url'],请求)
        if isinstance(结果,dict) and 结果.get('ok') is False:
            队列.结束(False)
            if callable(自身.属性.get('report')):
                自身.属性['report']('review.failed',{'message':(结果.get('error') or {}).get('message') or ''})
        else:
            队列.结束(True)
            if callable(自身.属性.get('report')):
                自身.属性['report']('review.submitted')
        自身.刷新()
