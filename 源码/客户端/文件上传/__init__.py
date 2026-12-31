'宿主文件上传服务：流式接入，以及会话持有的暂存回执'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import weakref
lazy from ...依赖.cordis import 服务
lazy from ...附件.附件 import 附件错误
lazy from uuid import uuid4
lazy from . import (
    http路由,
    协议,
    异常,
    运行时,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话
    from ...附件.附件 import 文件附件引用

__all__=['文件上传服务','http路由','协议','异常','运行时']

class 提示文件绑定守卫:
    '一条提示的凭证绑定。提交之后拆除不再恢复先前拥有者'
    def __init__(自身,回滚:可调用):
        '未提交就拆除时，用它恢复先前拥有者'
        自身._回滚=回滚
        自身._已结算=False

    def 提交(自身):
        '保持绑定，直到队列或历史观察退休这些凭证'
        自身._已结算=True

    def 拆除(自身):
        '未提交则恢复先前绑定。重复拆除无事'
        if 自身._已结算:
            return
        自身._已结算=True
        自身._回滚()

    def __enter__(自身)->提示文件绑定守卫:
        '进入 with，对应 using'
        return 自身

    def __exit__(自身,类型:object,值:object,回溯:object)->bool:
        '离开时拆除。异常继续向外抛'
        自身.拆除()
        return False

class 文件上传服务(服务):
    '按接收智能体的会话持有上传存储和暂存回执'
    依赖=['agents','attachments','commands','webServer']
    def __init__(自身,上下文:上下文,配置:object=None):
        '登记 fileUploads，并挂上命令解析、流式路由和会话观察'
        super().__init__(上下文,'fileUploads')
        自身._暂存=weakref.WeakKeyDictionary()#会话消失后表一起消失
        自身._智能体解析器=None
        def 登记路由()->可调用:
            '原始字节路由挂在网页服务上，随纤程拆除'
            return http路由.登记上传路由(上下文,自身)
        上下文.副作用(登记路由,'file-upload: streaming route')
        def 解析凭证(智能体:object,凭证标识:str)->文件附件引用|None:
            '命令提交时解析暂存凭证'
            return 自身.解析(智能体,凭证标识)
        def 登记命令解析器()->可调用:
            '挂到命令服务，返回拆除器'
            return 上下文.commands.登记文件回执解析器(解析凭证)
        上下文.副作用(登记命令解析器,'file-upload: command file receipt resolver')
        def 观察事件(派发对象:object,会话:会话,事件:dict):
            '用户消息带字符串 rpcId 时退休对应凭证'
            if 事件['type']!='user/message':
                return
            源=事件['data']['source']
            if 源['kind']!='user' or 'rpcId' not in 源:
                return
            if isinstance(源['rpcId'],str):
                自身._退休(会话,源['rpcId'])
        def 会话拆除(派发对象:object,会话:会话):
            '会话拆除时丢掉它的暂存表'
            自身._暂存.pop(会话,None)
        上下文.监听('session/event',观察事件)
        上下文.监听('session/disposed',会话拆除)

    def 登记智能体解析器(自身,解析器:可调用)->可调用:
        '登记冷会话用的普通智能体解析器。返回只卸这一次的拆除器'
        if 自身._智能体解析器 is not None:
            raise RuntimeError('文件上传：智能体解析器已经登记')
        自身._智能体解析器=解析器
        def 拆除():
            '只卸这一次登记的解析器'
            if 自身._智能体解析器 is 解析器:
                自身._智能体解析器=None
        return 拆除

    def 上传(自身,智能体:object,请求:dict,信号:object=None)->dict:
        '持久化一次编码上传，并暂存在目标智能体下。信号不中断存盘'
        参数={'data':请求['data']}
        if 'name' in 请求 and 请求['name'] is not None:
            参数['name']=请求['name']
        def 存盘()->文件附件引用:
            '准入这一份编码文件'
            return 自身.ctx.attachments.准入编码文件(参数)
        return 自身._提交(智能体,存盘)

    def 流式上传(自身,请求:dict)->dict:
        '为一个会话持久化原始分片，不把上传拼成一整段'
        会话标识=请求['sessionId']
        存活=自身.ctx.agents.获取(会话标识)
        if 存活 is not None:
            智能体=存活
        else:
            解析器=自身._智能体解析器
            if 解析器 is None:
                raise 异常.文件上传错误('session "'+str(会话标识)+'" is not attached')
            智能体=解析器(会话标识)
        参数={'data':请求['data']}#不把取消信号交给存储
        if 'name' in 请求 and 请求['name'] is not None:
            参数['name']=请求['name']
        def 存盘()->文件附件引用:
            '把原始分片交给附件存储'
            return 自身.ctx.attachments.保存文件流(参数)
        return 自身._提交(智能体,存盘)

    def 解析(自身,智能体:object,凭证标识:str)->文件附件引用|None:
        '在接收智能体的会话里解析一条暂存凭证。未知或别的会话返回 None'
        表=自身._暂存.get(智能体.session)
        if 表 is None:
            return None
        项=表.get(凭证标识)
        if 项 is None:
            return None
        return 项['file']

    def 绑定提示(自身,智能体:object,凭证标识列表:list,请求标识:str)->提示文件绑定守卫:
        '一条提示进入收件箱时绑定凭证。未提交就拆除时恢复先前拥有者'
        表=自身._暂存.get(智能体.session)
        已绑=[]
        for 凭证标识 in 凭证标识列表:
            上传项=None if 表 is None else 表.get(凭证标识)
            if 上传项 is None:
                raise 异常.文件上传错误('此会话没有上传该文件。')
            先前=上传项.get('requestId')
            已绑.append({'upload':上传项,'previous':先前})
        for 项 in 已绑:
            项['upload']['requestId']=请求标识
        def 回滚():
            '恢复写入之前的拥有者'
            for 项 in 已绑:
                上传项=项['upload']
                先前=项['previous']
                if 先前 is None:
                    上传项.pop('requestId',None)
                else:
                    上传项['requestId']=先前
        return 提示文件绑定守卫(回滚)

    def 退休提示(自身,智能体:object,请求标识:str):
        '退休被一条已移除队列接受的全部凭证'
        自身._退休(智能体.session,请求标识)

    def _提交(自身,智能体:object,存盘:可调用)->dict:
        '存盘成功后铸造凭证。子会话拒绝。存盘期间会话拆掉则拒绝'
        头=智能体.session.header
        if ('origin' in 头 and 头['origin']=='subagent'):
            raise 异常.文件上传错误('子会话不接受文件上传')
        try:
            文件=存盘()
        except 附件错误 as 错误:
            raise 异常.文件上传错误(str(错误)) from 错误
        except Exception as 错误:
            raise 异常.文件上传错误('保存上传文件失败：'+str(错误)) from 错误
        if 自身.ctx.agents.获取(智能体.id) is not 智能体:
            raise 异常.文件上传错误('会话 "'+str(智能体.id)+'" 在文件上传完成前已拆除')
        表=自身._暂存.get(智能体.session)
        if 表 is None:
            表={}
            自身._暂存[智能体.session]=表
        凭证标识=str(uuid4())
        表[凭证标识]={'file':文件}#先不绑定提示
        return {'receiptId':凭证标识,'file':文件}

    def _退休(自身,会话:会话,请求标识:str):
        '删掉绑在这个提示上的凭证。表空了就卸下会话'
        表=自身._暂存.get(会话)
        if 表 is None:
            return
        待删=[]#先收集，避免边遍历边删
        for 凭证标识,上传项 in 表.items():
            if 上传项.get('requestId')==请求标识:
                待删.append(凭证标识)
        for 凭证标识 in 待删:
            表.pop(凭证标识,None)
        if len(表)==0:
            自身._暂存.pop(会话,None)

default=文件上传服务
