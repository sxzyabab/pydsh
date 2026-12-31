'按作用域发送、取消，并持有草稿附件'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import uuid
lazy from ...依赖.cordis import 服务
lazy from .异常 import 不支持图片媒体类型,对话错误
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话存储

__all__=['会话控制器']

图片类型=('image/png','image/jpeg','image/webp','image/gif')


class 图片草稿附件:
    '''一份还没发出去的图片。
    预览地址在 FileReader 读完前是空串，宽高在解码前是 None，
    这两处都由浏览器的回调原地补上，所以它是可变运行态。'''

    def __init__(自身,标识:str,文件:object,页面:object):
        '刚收下的图片还没有预览地址和尺寸'
        自身.标识=标识
        自身.预览地址=''
        自身.文件=文件
        自身.页面=页面
        自身.宽度=None
        自身.高度=None

    def 读名字(自身)->str:
        '浏览器给的文件名。空串表示没给'
        return 自身.文件.name

    def 记预览(自身,地址:str):
        'FileReader 读完后的 data 地址'
        自身.预览地址=地址

    def 记尺寸(自身,宽度:object,高度:object):
        '图片解码后的固有宽高'
        自身.宽度=宽度
        自身.高度=高度

    def 转字典(自身)->dict:
        '草稿附件表里的形态。键与线协议一致'
        出={'kind':'image','id':自身.标识,'previewUrl':自身.预览地址,'file':自身.文件}
        if 自身.宽度 is not None:
            出['width']=自身.宽度
        if 自身.高度 is not None:
            出['height']=自身.高度
        return 出


@数据类(frozen=True)
class 文件草稿附件:
    '一份还没发出去、需要上传的文件'
    标识:str
    文件:object

    def 读名字(自身)->str:
        '浏览器给的文件名。空串表示没给'
        return 自身.文件.name

    def 转字典(自身)->dict:
        '草稿附件表里的形态。键与线协议一致'
        return {'kind':'file','id':自身.标识,'file':自身.文件}


@数据类(frozen=True)
class 上传进度:
    '''一次上传的状态。就绪时带收据，失败时带消息，其余两样为 None。'''
    状态:str
    已传:int
    总数:object=None
    收据标识:object=None
    收据文件:object=None
    消息:object=None

    def 转字典(自身)->dict:
        '上传状态表的形态。键与线协议一致'
        出={'status':自身.状态,'loaded':自身.已传}
        if 自身.总数 is not None:
            出['total']=自身.总数
        if 自身.收据标识 is not None:
            出['receiptId']=自身.收据标识
            出['file']=自身.收据文件
        if 自身.消息 is not None:
            出['message']=自身.消息
        return 出


class 会话控制器(服务):
    '根上的 conversation 服务。方法按调用方作用域找会话'
    提供服务名='conversation'
    def __init__(自身,上下文:上下文,配置:dict):
        '接上输入枢纽、阻断表和并发上传数'
        super().__init__(上下文,'conversation')
        自身.input=配置['input']
        自身.blocks=配置['blocks']
        自身.上传状态={}
        自身.草稿附件={}
        自身.上传操作={}
        自身.上传队列=[]
        自身.活动上传=0
        自身.最大并发=配置['maxConcurrentFileUploads']
        def 清理()->可调用:
            '纤程结束时中止上传'
            def 拆():
                '清掉草稿附件'
                自身.上传操作.clear()
                自身.上传队列.clear()
                自身.草稿附件.clear()
                自身.上传状态={}
                自身.变了文件上传()
            return 拆
        上下文.effect(清理,'conversation draft attachments')

    def 读文件上传(自身)->dict:
        '按标识的上传状态表'
        return {标识:进度.转字典() for 标识,进度 in 自身.上传状态.items()}

    def 变了文件上传(自身):
        '一次写入广播一次'
        自身.上下文.广播('conversation/uploads-changed')

    def send(自身,文本:str):
        '把纯文本按排队送进当前作用域'
        会话=自身.作用域会话('send')
        结果=会话.prompt([{'type':'text','text':文本}],'queue')
        if not 结果.get('ok'):
            错误=结果['error']
            raise 对话错误('conversation.send failed: '+错误['code']+': '+错误['message'])

    def sendSession(自身,会话:object,文本:str,附件标识:list,方式:str,信号:object=None)->dict:
        '一次宿主接纳。失败时附件仍留在登记表里'
        #接纳开始前，缺附件就直接失败
        附件=自身.resolveDraftAttachments(附件标识)
        if len(附件)!=len(附件标识):
            raise 对话错误('conversation.sendSession: one or more draft attachments are no longer available')
        def 文件上传(项:object)->上传进度:
            '必须已经就绪'
            状态=自身.上传状态.get(项.标识)
            if 状态 is None or 状态.状态!='ready':
                raise 对话错误('conversation.sendSession: one or more files have not finished uploading')
            return 状态
        #图片收成待定预览，文件必须已经上传就绪
        待定=[]
        for 项 in 附件:
            if isinstance(项,图片草稿附件):
                值={'previewUrl':项.预览地址}
                if 项.读名字()!='':
                    值['name']=项.读名字()
                if 项.宽度 is not None:
                    值['width']=项.宽度
                if 项.高度 is not None:
                    值['height']=项.高度
                待定.append({'type':'image','value':值})
            else:
                待定.append({'type':'file','value':文件上传(项).收据文件})
        #同一批附件再拼成送出的内容
        内容=[]
        for 项 in 附件:
            if isinstance(项,图片草稿附件):
                内容.append({'type':'image',**自身.编码图片(项)})
            else:
                内容.append({'type':'file','receiptId':文件上传(项).收据标识})
        if 文本!='':
            内容.append({'type':'text','text':文本})
        def 退役时(结算:dict):
            '观察回声后结算这一批附件'
            return 自身.结算附件(会话.sessionId,附件,结算)
        #内容齐了就请宿主接纳这一次提交
        句柄=会话.beginSubmission({
            'mode':方式,
            'text':文本,
            'attachments':待定,
            'onRetire':退役时,
        })
        结果=会话.prompt(内容,方式,信号,句柄['requestId'])
        if not 结果.get('ok'):
            return {'kind':'error'}
        return {'kind':'success'}

    def createDrafts(自身,会话标识:str,文件列:list,页面:object,完成:可调用|None=None)->list:
        '图片读成 data 地址，其他文件马上开始上传'
        if 完成 is None:
            完成=会话控制器.空操作
        出=[]
        for 文件 in 文件列:
            if 会话控制器.是图片媒体类型(getattr(文件,'type','')):
                附件=会话控制器.读浏览器图片(文件,页面,完成)
                自身.草稿附件[附件.标识]=附件
                出.append(附件.转字典())
                continue
            附件=文件草稿附件(标识=str(uuid.uuid4()),文件=文件)
            自身.草稿附件[附件.标识]=附件
            自身.开始文件上传(会话标识,附件)
            出.append(附件.转字典())
        return 出

    def retryFileUpload(自身,会话标识:str,标识:str):
        '只重试失败了的文件'
        附件=自身.草稿附件.get(标识)
        if not isinstance(附件,文件草稿附件):
            return
        状态=自身.上传状态.get(标识)
        if 状态 is None or 状态.状态!='error':
            return
        自身.开始文件上传(会话标识,附件)

    def rebindDraftFiles(自身,会话标识:str,标识列:list):
        '工作区切换后给带走的文件重新上传'
        for 标识 in 标识列:
            附件=自身.草稿附件.get(标识)
            if isinstance(附件,文件草稿附件):
                自身.开始文件上传(会话标识,附件)

    def 开始文件上传(自身,会话标识:str,附件:文件草稿附件):
        '排队上传，受并发上限'
        标记=object()
        自身.上传状态[附件.标识]=上传进度(状态='uploading',已传=0)
        自身.变了文件上传()
        自身.上传操作[附件.标识]={'标记':标记}
        def 跑():
            '传到 fileUpload。失败写成 error'
            try:
                if 自身.上传操作.get(附件.标识,{}).get('标记') is not 标记:
                    return
                名=附件.读名字() if 附件.读名字()!='' else None
                def 进度(进展:dict):
                    '还是这一次才更新进度'
                    if 自身.上传操作.get(附件.标识,{}).get('标记') is not 标记:
                        return
                    if 附件.标识 not in 自身.上传状态:
                        return
                    自身.上传状态[附件.标识]=上传进度(状态='uploading',已传=进展['loaded'],总数=进展.get('total'))
                    自身.变了文件上传()
                结果=自身.ctx.fileUpload.上传(会话标识,附件.文件,名,None,进度)
                if 自身.上传操作.get(附件.标识,{}).get('标记') is not 标记:
                    return
                if 附件.标识 not in 自身.上传状态:
                    return
                if 结果.get('ok'):
                    值=结果['value']
                    自身.上传状态[附件.标识]=上传进度(
                        状态='ready',已传=0,
                        收据标识=值['receiptId'],收据文件=值['file'],
                    )
                else:
                    自身.上传状态[附件.标识]=上传进度(状态='error',已传=0,消息=结果['error']['message'])
                自身.变了文件上传()
            except Exception as 错误:
                if 自身.上传操作.get(附件.标识,{}).get('标记') is not 标记:
                    return
                if 附件.标识 in 自身.上传状态:
                    自身.上传状态[附件.标识]=上传进度(状态='error',已传=0,消息=str(错误))
                自身.变了文件上传()
            finally:
                if 自身.上传操作.get(附件.标识,{}).get('标记') is 标记:
                    del 自身.上传操作[附件.标识]
        自身.上传队列.append(跑)
        自身.抽上传()

    def 抽上传(自身):
        '并发没满就再启动一个'
        while 自身.活动上传<自身.最大并发 and len(自身.上传队列)>0:
            任务=自身.上传队列.pop(0)
            自身.活动上传+=1
            try:
                任务()
            finally:
                自身.活动上传-=1

    def resolveDraftAttachments(自身,标识列:list)->list:
        '还活着的草稿附件，按请求顺序'
        出=[]
        for 标识 in 标识列:
            附件=自身.草稿附件.get(标识)
            if 附件 is not None:
                出.append(附件)
        return 出

    def releaseDraftAttachment(自身,标识:str):
        '中止上传并放掉草稿'
        附件=自身.草稿附件.get(标识)
        if 附件 is None:
            return
        if 标识 in 自身.上传操作:
            del 自身.上传操作[标识]
        del 自身.草稿附件[标识]
        if isinstance(附件,图片草稿附件):
            return
        当前=自身.上传状态
        自身.上传状态={键:值 for 键,值 in 当前.items() if 键!=标识}
        自身.变了文件上传()

    def releaseDraftAttachments(自身,附件列:list):
        '放掉这一批'
        for 附件 in 附件列:
            自身.releaseDraftAttachment(附件['id'])

    def updateQueue(自身,项标识:object,动作:dict):
        '改队列。插话不可用或条目没了就安静返回'
        会话=自身.作用域会话('updateQueue')
        结果=会话.updateQueue(项标识,动作)
        if not 结果.get('ok'):
            码=结果['error']['code']
            if 动作.get('kind')=='steer' and 码 in ('session/steer-unavailable','session/queue-item-not-found'):
                return
            raise 对话错误('conversation.updateQueue failed: '+码+': '+结果['error']['message'])

    def loadOlder(自身):
        '再拉一页更早的历史'
        自身.作用域会话('loadOlder').loadOlder()

    def 作用域会话(自身,操作:str)->object:
        '没有作用域或绑定就失败'
        标识=自身.作用域标识(操作)
        绑定=自身.要求会话().binding(标识)
        if 绑定 is None:
            raise 对话错误('conversation.'+操作+': session "'+str(标识)+'" resolved no binding')
        return 绑定.session

    def 作用域标识(自身,操作:str)->str:
        '从调用方上下文读会话标识'
        标识=自身.要求会话().scopeOf(自身.ctx)
        if 标识 is None:
            raise 对话错误('conversation.'+操作+' requires a session scope — address one via ctx.sessions.scope(id).conversation')
        return 标识

    def 要求会话(自身)->会话存储:
        '会话服务必须在'
        会话=自身.ctx.get('sessions')
        if 会话 is None:
            raise 对话错误('conversation: sessions service unavailable')
        return 会话

    def 结算附件(自身,会话标识:str,附件列:list,退役:dict):
        '观察到回声后放掉草稿。图片预览交给界面会话缓存'
        if 退役.get('reason')!='observed':
            return
        界面=自身.ctx.get('uiConversation')
        下标=0
        for 附件 in 附件列:
            活=自身.草稿附件.get(附件.标识)
            引用=None
            if isinstance(退役.get('attachments'),list) and 下标<len(退役['attachments']):
                引用=退役['attachments'][下标]
            下标+=1
            if 活 is None:
                continue
            if isinstance(附件,文件草稿附件):
                自身.releaseDraftAttachment(附件.标识)
                continue
            del 自身.草稿附件[附件.标识]
            if 引用 is not None and 'mediaType' in 引用 and 界面 is not None:
                界面.seedImageUrl(会话标识,引用,附件.预览地址)

    def 编码图片(自身,附件:图片草稿附件)->dict:
        '图片的线文。data 地址拆成媒体类型与 base64'
        地址=附件.预览地址
        if not 地址.startswith('data:'):
            raise 对话错误('conversation: image is still being read')
        头,_,数据=地址.partition(',')
        if ';base64' not in 头:
            raise 对话错误('conversation: image data is not base64')
        媒体=头[5:].split(';')[0]
        出={'mediaType':会话控制器.图片媒体类型(媒体),'data':数据}
        名=附件.读名字()
        if 名!='':
            出['name']=名
        return 出

    @staticmethod
    def 空操作():
        '没有要做的'
        return None

    @staticmethod
    def 是图片媒体类型(值:object)->bool:
        '浏览器声明的类型是不是接受的图片'
        return 值 in 图片类型

    @staticmethod
    def 图片媒体类型(值:str)->str:
        '不是四种图片就抛不支持'
        if 值 not in 图片类型:
            raise 不支持图片媒体类型(值)
        return 值

    @staticmethod
    def 读浏览器图片(文件:object,页面:object,完成:可调用)->图片草稿附件:
        '图片读成 data 地址，预览与线文都用同一份。读完通知界面刷新'
        附件=图片草稿附件(标识=str(uuid.uuid4()),文件=文件,页面=页面)
        读=页面.FileReader()

        def 读完(_事件:object=None):
            '读到地址后补上预览，再补尺寸'
            附件.记预览(str(读.result))
            会话控制器.探尺寸(附件,页面,完成)
            完成()

        读.onload=读完
        读.readAsDataURL(文件)
        return 附件

    @staticmethod
    def 探尺寸(附件:图片草稿附件,页面:object,完成:可调用):
        '图片解码后补上宽高。页面没有 Image 构造器就跳过'
        地址=附件.预览地址
        if 地址=='':
            return
        构造=页面.Image
        if 构造 == None:
            return
        图=构造()

        def 载入(_事件:object=None):
            '记下固有宽高并通知界面'
            附件.记尺寸(图.naturalWidth,图.naturalHeight)
            完成()

        图.onload=载入
        图.src=地址
