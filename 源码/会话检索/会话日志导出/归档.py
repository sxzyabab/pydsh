'把一条会话的逻辑日志和它引用的附件打成 ZIP'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import io,json,re,zipfile
lazy from dataclasses import dataclass as 数据类
lazy from ...基础设施.通用工具 import 紧凑json编码#对齐 JSON.stringify
lazy from ...内核.会话 import 会话格式版本#当代格式版本
lazy from ...附件.本地附件 import 引用工具
lazy from ...会话.会话格式 import 会话格式文件名工具#规范日志文件名
lazy from ...会话.会话持久化 import 会话持久化未找到错误#缺席不是失败
if 仅类型检查:
    from ...依赖.cordis import 上下文

默认会话日志压缩级别=6#没写压缩级别时用 6
会话日志文件名=会话格式文件名工具.会话格式日志文件名(会话格式版本)#当代规范文件名
#各入口的 信号 是上游的取消观察点；Python 侧没有中止机制，收下不用


@数据类(frozen=True)
class 导出依赖:
    '导出要用的服务。没挂上的那几项是 None，由调用方决定是否可用'
    会话查询:object
    会话持久化:object
    附件:object
    活会话库:object

    @classmethod
    def 从上下文(类,上下文:上下文)->导出依赖:
        '按服务名从这一棵服务端树上取导出要的四项'
        return 类(
            上下文.获取服务('sessionQuery'),
            上下文.获取服务('sessionPersistence'),
            上下文.获取服务('attachments'),
            上下文.获取服务('sessions'),
        )

    def 可用(自身)->bool:
        '流式导出实际读取的三个服务都在'
        return 自身.会话查询 is not None and 自身.会话持久化 is not None and 自身.附件 is not None

    def 冲刷活会话日志(自身,标识:str,信号:object=None):
        '读逻辑日志之前，把仍在内存里的这一条冲过耐久屏障。冷会话没有可冲的'
        if 自身.活会话库 is None:
            return
        会话=自身.活会话库.获取(标识)
        if 会话 is None:
            return
        自身.活会话库.冲洗(会话)


@数据类(frozen=True)
class 压缩包文本条目:
    'ZIP 里的一条文本，按 UTF-8 写入'
    路径:str
    正文:str


@数据类(frozen=True)
class 压缩包字节条目:
    'ZIP 里的一条整份字节，来自一张读回的图片'
    路径:str
    字节:bytes


@数据类(frozen=True)
class 压缩包分块条目:
    'ZIP 里的一条按块写入的文件，不整份读进内存'
    路径:str
    分块:object


class 附件引用表:
    '一份导出里被引用的图片与文件，按标识去重。键与值都是日志里的原始引用'
    def __init__(自身):
        '两张表都从空开始'
        自身.图片表={}
        自身.文件表={}

    def 收集内容(自身,内容:object):
        '从已声明的 V4 内容数组里收集直接的图片块和文件块'
        if not isinstance(内容,list):
            return
        for 内容块 in 内容:
            if not isinstance(内容块,dict):
                continue
            附件=内容块.get('attachment')
            if 内容块.get('type')=='image' and isinstance(附件,dict):
                自身.图片表[str(附件.get('attachmentId'))]=附件
            if 内容块.get('type')=='file' and isinstance(附件,dict):
                # 同一附件可以有不同存储名，键要把标识和名字拼在一起
                自身.文件表[str(附件.get('attachmentId'))+'\0'+str(附件.get('name'))]=附件

    def 收集日志(自身,文本:str):
        '扫描一份已存日志，把附件引用并进两张表。解析不了的行没有附件'
        # 附件在 content、message、inserted、摘要，或流式块结束的 block 里
        for 行 in 文本.split('\n'):
            if 行=='':
                continue
            try:
                事件=json.loads(行)
            except json.JSONDecodeError:
                continue
            if not isinstance(事件,dict):
                continue
            数据=事件.get('data')
            if not isinstance(数据,dict):
                continue
            类型=事件.get('type')
            if 类型 in ('user/message','tool/ptc-dispatch'):
                自身.收集内容(数据.get('content'))
                continue
            if 类型 in ('system/message','developer/message','tool/result','team/message/queued'):
                消息=数据.get('message')
                内容=消息.get('content') if isinstance(消息,dict) else None
                自身.收集内容(内容)
                continue
            if 类型=='agent/inbox/spliced':
                插入=数据.get('inserted')
                if isinstance(插入,list):
                    for 消息 in 插入:
                        if isinstance(消息,dict):
                            自身.收集内容(消息.get('content'))
                continue
            if 类型=='compaction/summary':
                自身.收集内容(数据.get('summary'))
                自身.收集内容(数据.get('rawOutput'))
                continue
            if 类型=='assistant/message':
                消息=数据.get('message')
                内容=消息.get('content') if isinstance(消息,dict) else None
                自身.收集内容(内容)
            elif 类型!='assistant/attempt':
                continue
            流=数据.get('stream')
            if not isinstance(流,list):
                continue
            for 记录 in 流:
                if not isinstance(记录,dict) or 记录.get('type')!='chunk':
                    continue
                流块=记录.get('chunk')
                if isinstance(流块,dict) and 流块.get('type')=='block-end':
                    自身.收集内容([流块.get('block')])

    def 图片引用们(自身)->tuple:
        '按首次出现的顺序交出图片引用'
        return tuple(自身.图片表.values())

    def 文件引用们(自身)->tuple:
        '按首次出现的顺序交出文件引用'
        return tuple(自身.文件表.values())


class 会话日志文本工具:
    '一份会话的逻辑日志文本：从持久化读出来，编成规范 JSONL'
    @staticmethod
    def 序列化(会话头:dict,事件列表:list)->str:
        '把头和事件编成规范 JSONL：一行头，之后每个事件一行，末尾再换行'
        行={#物理头，键序跟当前 v2 头一致
            'type':'session',
            'version':会话头['version'],
            'id':会话头['id'],
            'createdAt':会话头['createdAt'],
        }
        if 'cwd' in 会话头:
            行['cwd']=会话头['cwd']
        if 'parentSession' in 会话头:
            行['parentSession']=会话头['parentSession']
        行['isSeeded']=会话头['isSeeded']
        if 'origin' in 会话头:
            行['origin']=会话头['origin']
        # 缺这个键或显式空都写成 0，这一列在磁盘上必有
        深度=会话头['delegationDepth'] if 'delegationDepth' in 会话头 else 0
        if 深度 is None:
            深度=0
        行['delegationDepth']=深度
        if 'agentPreset' in 会话头:
            行['agentPreset']=会话头['agentPreset']
        行列表=[紧凑json编码(行)]
        for 事件 in 事件列表:
            行列表.append(紧凑json编码(事件))
        return '\n'.join(行列表)+'\n'

    @staticmethod
    def 读取(持久化:object,标识:str,信号:object=None)->str|None:
        '经读句柄读完整逻辑日志并序列化。会话不存在时返回 None，其它失败照样抛'
        try:
            句柄=持久化.打开(标识,'read',None)
        except 会话持久化未找到错误:
            return None
        with 句柄:
            # 从序号 0 读到末尾，不另传选项
            结果=句柄.读取事件切片(0,None,None)
            return 会话日志文本工具.序列化(句柄.header,结果['events'])


class 会话日志归档工具:
    '一次导出的 ZIP：条目顺序、路径形状与写出'
    媒体类型扩展={#光栅媒体的扩展名
        'image/png':'png',
        'image/jpeg':'jpg',
        'image/webp':'webp',
        'image/gif':'gif',
    }
    安全段正则=re.compile(r'[^A-Za-z0-9_-]')#会话标识里不能进路径的字符
    文件名非法=re.compile(r'[\\/\x00-\x1f\x7f]')#附件名里的分隔符和控制符

    @staticmethod
    def 安全标识段(标识:object)->str:
        '把会话标识收成一个 ZIP 路径段。斜杠、点段和分隔符都换成下划线'
        return 会话日志归档工具.安全段正则.sub('_',str(标识))

    @staticmethod
    def 归档文件名(会话标识:object)->str:
        '根会话这份导出归档的下载文件名'
        return 'dsh-session-'+会话日志归档工具.安全标识段(会话标识)+'.zip'

    @staticmethod
    def 条目(依赖:导出依赖,根内容:str,会话标识:str,含后代:bool,信号:object=None):
        '按 ZIP 顺序交出根日志、子会话日志，然后是去重后的图片和文件'
        引用表=附件引用表()
        引用表.收集日志(根内容)
        yield 压缩包文本条目(会话日志文件名,根内容)
        if 含后代:
            # 根标识先占住，避免谱系里再把自己收成子会话
            见过标识={会话标识}

            def 收集(节点列表:tuple|list):
                '按谱系顺序交出子会话日志，并继续往下'
                for 节点 in 节点列表:
                    标识=节点.会话.会话头['id']
                    if 标识 in 见过标识:
                        continue
                    见过标识.add(标识)
                    依赖.冲刷活会话日志(标识,信号)
                    文本=会话日志文本工具.读取(依赖.会话持久化,标识,信号)
                    if 文本 is None:
                        # 没有落盘日志就中止，不能静默少导一份
                        raise RuntimeError('子智能体「'+str(标识)+'」没有已存储的日志')
                    引用表.收集日志(文本)
                    子路径='subagents/'+会话日志归档工具.安全标识段(标识)+'/'+会话日志文件名
                    yield 压缩包文本条目(子路径,文本)
                    yield from 收集(节点.后代)

            谱系=依赖.会话查询.追踪会话谱系(会话标识)
            yield from 收集(谱系.后代)
        for 引用 in 引用表.图片引用们():
            图像结果=依赖.附件.读取图像(引用)
            # 未知媒体类型让这张表直接失败
            收好的=引用工具.收引用(引用)
            扩展=会话日志归档工具.媒体类型扩展[收好的.媒体类型]
            yield 压缩包字节条目('media/'+str(收好的.附件标识)+'.'+扩展,图像结果.数据)
        for 引用 in 引用表.文件引用们():
            摘要=str(引用['attachmentId'])
            if 摘要.startswith('sha256:'):
                摘要=摘要[len('sha256:'):]
            名=会话日志归档工具.文件名非法.sub('_',str(引用['name']))
            if 名=='.' or 名=='..' or 名=='':
                名='file'
            # 文件仍按块交出去，不把整份读进这一条
            路径='files/'+摘要[:2]+'/'+摘要+'/'+名
            yield 压缩包分块条目(路径,依赖.附件.读取文件流(引用))

    @staticmethod
    def 流式(依赖:导出依赖,根内容:str,会话标识:str,含后代:bool,压缩级别:int,信号:object):
        '把导出条目打成一份 ZIP。中途失败不交出截断归档'
        缓冲=io.BytesIO()
        归档=zipfile.ZipFile(缓冲,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=压缩级别)
        try:
            for 条目项 in 会话日志归档工具.条目(依赖,根内容,会话标识,含后代,信号):
                if isinstance(条目项,压缩包文本条目):
                    归档.writestr(条目项.路径,条目项.正文.encode('utf-8'))
                elif isinstance(条目项,压缩包字节条目):
                    归档.writestr(条目项.路径,bytes(条目项.字节))
                elif isinstance(条目项,压缩包分块条目):
                    # 文件按块写，不把整份留在内存里
                    目标=归档.open(条目项.路径,'w')
                    try:
                        for 文件块 in 条目项.分块:
                            if 文件块 is not None and len(文件块)>0:
                                目标.write(bytes(文件块))
                    finally:
                        目标.close()
                else:
                    raise RuntimeError('会话日志导出：未知的压缩包条目 '+type(条目项).__name__)
        finally:
            # ZIP 的中央目录要等关闭时才写完
            归档.close()
        yield 缓冲.getvalue()

__all__=[#与上游具名导出一致
    '默认会话日志压缩级别','导出依赖','会话日志文件名',
    '会话日志文本工具','会话日志归档工具',
]
