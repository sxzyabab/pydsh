'把一条会话的逻辑日志和它引用的附件打成 ZIP'
import io,json,re,zipfile
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 紧凑json编码#对齐 JSON.stringify
from ...内核.会话 import 会话格式版本#当代格式版本
from ...会话.会话格式 import 会话格式日志文件名#规范日志文件名
from ...会话.会话持久化 import 会话持久化未找到错误#缺席不是失败

默认会话日志压缩级别=6#没写压缩级别时用 6
会话日志文件名=会话格式日志文件名(会话格式版本)#当代规范文件名
媒体类型扩展={#光栅媒体的扩展名
    'image/png':'png',
    'image/jpeg':'jpg',
    'image/webp':'webp',
    'image/gif':'gif',
}
安全段正则=re.compile(r'[^A-Za-z0-9_-]')#会话标识里不能进路径的字符
文件名非法=re.compile(r'[\\/\x00-\x1f\x7f]')#附件名里的分隔符和控制符

@数据类(frozen=True)
class 导出依赖:
    '导出要用的服务。没挂上的那几项是 None，由调用方决定是否可用'
    会话查询:object
    会话持久化:object
    附件:object
    活会话库:object

    def 可用(自身):
        '流式导出实际读取的三个服务都在'
        return 自身.会话查询 is not None and 自身.会话持久化 is not None and 自身.附件 is not None

@数据类(frozen=True)
class 压缩包条目:
    'ZIP 里的一条。有正文、有字节、其余按分块，空串和 null 也算有这个字段'
    路径:str
    正文:object=None
    字节:object=None
    分块:object=None
    有正文:bool=False
    有字节:bool=False

def 会话日志导出依赖(上下文):
    '解析导出要的持久化、检索、附件，以及可选的活会话库'
    return 导出依赖(
        上下文.获取服务('sessionQuery'),
        上下文.获取服务('sessionPersistence'),
        上下文.获取服务('attachments'),
        上下文.获取服务('sessions'),
    )

def 冲刷活会话日志(依赖,标识,信号=None):
    '读逻辑日志之前，把仍在内存里的这一条冲过耐久屏障。冷会话没有可冲的'
    if 依赖.活会话库 is None:
        return
    会话=依赖.活会话库.获取(标识)
    if 会话 is None:
        return
    依赖.活会话库.冲洗(会话)


def 序列化会话日志(会话头,事件列表):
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


def 读会话日志文本(持久化,标识,信号=None):
    '经读句柄读完整逻辑日志并序列化。会话不存在时返回 None，其它失败照样抛'
    try:
        句柄=持久化.打开(标识,'read',None)
    except 会话持久化未找到错误:
        return None
    try:
        # 从序号 0 读到末尾，不另传信号
        结果=句柄.读取事件切片(0,None,None)
        return 序列化会话日志(句柄.header,结果['events'])
    finally:
        句柄.关闭()


def 收集附件引用(内容,图片表,文件表):
    '从已声明的 V4 内容数组里收集直接的图片块和文件块'
    if not isinstance(内容,list):
        return
    for 内容块 in 内容:
        if not isinstance(内容块,dict):
            continue
        附件=内容块.get('attachment')
        if 内容块.get('type')=='image' and isinstance(附件,dict):
            图片表[str(附件.get('attachmentId'))]=附件
        if 内容块.get('type')=='file' and isinstance(附件,dict):
            # 同一附件可以有不同存储名，键要把标识和名字拼在一起
            文件表[str(附件.get('attachmentId'))+'\0'+str(附件.get('name'))]=附件


def 安全会话标识段(标识):
    '把会话标识收成一个 ZIP 路径段。斜杠、点段和分隔符都换成下划线'
    return 安全段正则.sub('_',str(标识))


def 会话日志zip文件名(会话标识):
    '根会话这份导出归档的下载文件名'
    return 'dsh-session-'+安全会话标识段(会话标识)+'.zip'


def 会话日志zip条目(依赖,根内容,会话标识,含后代,信号=None):
    '按 ZIP 顺序交出根日志、子会话日志，然后是去重后的图片和文件'
    图片表={}
    文件表={}
    def 记下附件(文本):
        '扫描一份已存日志，把附件引用并进上面两张表。解析不了的行没有附件'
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
                收集附件引用(数据.get('content'),图片表,文件表)
                continue
            if 类型 in ('system/message','developer/message','tool/result','team/message/queued'):
                消息=数据.get('message')
                内容=消息.get('content') if isinstance(消息,dict) else None
                收集附件引用(内容,图片表,文件表)
                continue
            if 类型=='agent/inbox/spliced':
                插入=数据.get('inserted')
                if isinstance(插入,list):
                    for 消息 in 插入:
                        if isinstance(消息,dict):
                            收集附件引用(消息.get('content'),图片表,文件表)
                continue
            if 类型=='compaction/summary':
                收集附件引用(数据.get('summary'),图片表,文件表)
                收集附件引用(数据.get('rawOutput'),图片表,文件表)
                continue
            if 类型=='assistant/message':
                消息=数据.get('message')
                内容=消息.get('content') if isinstance(消息,dict) else None
                收集附件引用(内容,图片表,文件表)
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
                    收集附件引用([流块.get('block')],图片表,文件表)

    # 根标识先占住，避免谱系里再把自己收成子会话
    见过标识={会话标识}

    def 收集(节点列表):
        '按谱系顺序交出子会话日志，并继续往下'
        for 节点 in 节点列表:
            标识=节点['session']['header']['id']
            if 标识 in 见过标识:
                continue
            见过标识.add(标识)
            冲刷活会话日志(依赖,标识,信号)
            文本=读会话日志文本(依赖.会话持久化,标识,信号)
            if 文本 is None:
                # 没有落盘日志就中止，不能静默少导一份
                raise RuntimeError('子智能体「'+str(标识)+'」没有已存储的日志')
            记下附件(文本)
            yield 压缩包条目('subagents/'+安全会话标识段(标识)+'/'+会话日志文件名,文本,None,None,True)
            yield from 收集(节点['descendants'])

    记下附件(根内容)
    yield 压缩包条目(会话日志文件名,根内容,None,None,True)
    if 含后代:
        谱系=依赖.会话查询.追踪会话谱系(会话标识)
        yield from 收集(谱系['descendants'])
    for 引用 in 图片表.values():
        图像结果=依赖.附件.读取图像(引用)
        # 未知媒体类型让这张表直接失败
        扩展=媒体类型扩展[引用['mediaType']]
        yield 压缩包条目('media/'+str(引用['attachmentId'])+'.'+扩展,None,图像结果['data'],None,False,True)
    for 引用 in 文件表.values():
        摘要=str(引用['attachmentId'])
        if 摘要.startswith('sha256:'):
            摘要=摘要[len('sha256:'):]
        名=文件名非法.sub('_',str(引用['name']))
        if 名=='.' or 名=='..' or 名=='':
            名='file'
        路径='files/'+摘要[:2]+'/'+摘要+'/'+名
        # 文件仍按块交出去，不把整份读进这一条
        yield 压缩包条目(路径,None,None,依赖.附件.读取文件流(引用))


class 响应容量门:
    '同步生成器在交出下一块之前检查取消。调用方来取，才算拉开了容量'
    def __init__(自身):
        '还没有挂起的生产者'
        自身._待放=None

    def 等待(自身,信号):
        '取消则抛出。下一次拉取由生成器的调用方决定'

    def 已拉取(自身):
        '消费方取走一块后放开生产者'
        待放=自身._待放
        自身._待放=None
        if callable(待放):
            待放()


def 流式会话日志zip(依赖,根内容,会话标识,含后代,压缩级别,信号):
    '把导出条目打成一份 ZIP。中途失败不交出截断归档'
    容量门=响应容量门()

    def 生成():
        '全部条目成功后才交出字节。失败时缓冲作废'
        缓冲=io.BytesIO()
        归档=zipfile.ZipFile(缓冲,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=压缩级别)
        try:
            for 条目 in 会话日志zip条目(依赖,根内容,会话标识,含后代,信号):
                容量门.等待(信号)
                if 条目.有正文:
                    归档.writestr(条目.路径,条目.正文.encode('utf-8'))
                elif 条目.有字节:
                    归档.writestr(条目.路径,bytes(条目.字节))
                else:
                    # 文件按块写，不把整份留在这一张表里
                    目标=归档.open(条目.路径,'w')
                    try:
                        for 文件块 in 条目.分块:
                            容量门.等待(信号)
                            if 文件块 is not None and len(文件块)>0:
                                目标.write(bytes(文件块))
                    finally:
                        目标.close()
        finally:
            # ZIP 的中央目录要等关闭时才写完
            归档.close()
        容量门.等待(信号)
        数据=缓冲.getvalue()
        容量门.已拉取()
        yield 数据

    return 生成()


__all__=[#与上游具名导出一致
    '默认会话日志压缩级别','会话日志导出依赖','冲刷活会话日志','会话日志文件名',
    '序列化会话日志','读会话日志文本','会话日志zip文件名','会话日志zip条目',
    '流式会话日志zip',
]
