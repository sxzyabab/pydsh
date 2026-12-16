'DeepSeek Files API 上传复用、作废与配额恢复'
import threading
from dataclasses import dataclass as 数据类
from ...llm import 语言模型错误 as 大模型错误
from ....基础设施.通用工具 import 当前毫秒
from .文件接口 import 深求文件客户端,是否文件配额错误
from ..模型与定价.消息接口 import 消息接口根
from .上传索引 import 深求文件作用域摘要,深求上传索引,上传记录,提交结果

__all__=['最大图片字节','深求文件仓','上传结果','自有文件摘要']

最大图片字节=32*1024*1024
自有文件前缀='dsh-'

@数据类(frozen=True)
class 上传结果:
    '缓存命中或新上传后的映射'
    记录:object
    已上传:bool

@数据类(frozen=True)
class 自有文件摘要:
    '回收时记下的自有远程文件'
    标识:object
    创建于:int

def 文件作用域(连接):
    'Files 资源父 URL 标识上传命名空间'
    return 深求文件作用域摘要(消息接口根(连接['baseURL']),连接['apiKey'])

def 扩展名(媒体类型):
    '媒体类型到文件扩展名'
    if 媒体类型=='image/png':
        return 'png'
    if 媒体类型=='image/jpeg':
        return 'jpeg'
    if 媒体类型=='image/webp':
        return 'webp'
    return 'gif'

def 文件名(版本):
    '自有文件名'
    附件=str(版本.附件.附件标识)[len('sha256:'):len('sha256:')+16]
    变体=str(版本.变体标识)[len('sha256:'):len('sha256:')+8]
    return 自有文件前缀+附件+'-'+变体+'.'+扩展名(版本.媒体类型)

class 深求文件仓:
    '用户作用域耐久文件标识复用'
    def __init__(自身,选项=None):
        '可注入索引、时钟与传输'
        if 选项 is None:
            选项={}
        自身.索引=选项['index'] if 'index' in 选项 else 深求上传索引()
        自身.现在=选项['now'] if 'now' in 选项 else 当前毫秒
        自身.发请求=选项.get('fetch')
        自身.互斥锁=threading.Lock()

    def 客户端(自身,连接):
        '按连接快照构造 Files 客户端'
        选项={'baseURL':连接['baseURL'],'apiKey':连接['apiKey']}
        if 连接.get('accountCredential') is not None:
            选项['accountCredential']=连接['accountCredential']
        if 自身.发请求 is not None:
            选项['fetch']=自身.发请求
        return 深求文件客户端(选项)

    def 确保已上传(自身,版本,连接,政策):
        '解析或上传一张确定性请求图'
        with 自身.互斥锁:
            return 自身.确保一次(版本,连接,政策)

    def 确保一次(自身,版本,连接,政策):
        '单次上传或命中缓存'
        if 版本.字节数>最大图片字节:
            raise 大模型错误('DeepSeek 图片超过每张 32 MiB 的上限。','INVALID_REQUEST')
        作用域=文件作用域(连接)
        现在=自身.现在()
        边距毫秒=政策.刷新边距秒*1000
        缓存=自身.索引.获取记录(作用域,版本.变体标识,现在,边距毫秒)
        if 缓存 is not None:
            return 上传结果(缓存,False)
        客户端=自身.客户端(连接)
        def 上传():
            '提交字节并校验响应长度'
            远程=客户端.上传({
                'data':版本.数据,
                'mediaType':版本.媒体类型,
                'filename':文件名(版本),
                'expiresAfterSeconds':政策.过期秒,
            })
            if 远程['bytes']!=len(版本.数据):
                raise 大模型错误('DeepSeek Files API 上传响应与提交的图片不一致。','INVALID_RESPONSE')
            return 上传记录(
                作用域,
                版本.附件.附件标识,
                版本.变体标识,
                远程['id'],
                远程['bytes'],
                远程['createdAt']*1000,
                远程['expiresAt']*1000,
            )
        try:
            候选=上传()
        except Exception as 错误:
            if not 是否文件配额错误(错误):
                raise 错误
            删掉个数=自身.回收最旧自有(连接,政策.配额清理批)
            if 删掉个数==0:
                raise 错误
            候选=上传()
        提交=自身.索引.提交(候选,自身.现在(),边距毫秒)
        if not 提交.接受:
            try:
                客户端.删除(候选.文件标识)
            except Exception:
                pass#删除只是回收未接受的远端文件；删不掉不改变上传被拒的结局
        return 上传结果(提交.记录,提交.接受)

    def 作废(自身,版本,文件号,连接):
        '模型请求拒远程 id 后作废精确本地映射'
        自身.索引.移除(文件作用域(连接),版本.变体标识,文件号)

    def 释放(自身,版本,连接,政策):
        '删除索引中的远程文件并去掉本地映射'
        作用域=文件作用域(连接)
        记录=自身.索引.获取记录(作用域,版本.变体标识,自身.现在(),政策.刷新边距秒*1000)
        if 记录 is None:
            return False
        自身.客户端(连接).删除(记录.文件标识)
        自身.索引.移除(作用域,版本.变体标识,记录.文件标识)
        return True

    def 回收最旧自有(自身,连接,数量):
        '删除文件名标识为 harness 自有的最旧提供方文件'
        客户端=自身.客户端(连接)
        之后=None
        自有=[]
        while True:
            选项={'limit':1000}
            if 之后 is not None:
                选项['after']=之后
            文件页=客户端.列出(选项)
            for 文件 in 文件页['data']:
                if not 文件['filename'].startswith(自有文件前缀):
                    continue
                自有.append(自有文件摘要(文件['id'],文件['createdAt']))
            def 读取创建于(文件项):
                '回收顺序按创建时间'
                return 文件项.创建于
            自有.sort(key=读取创建于)
            自有=自有[:数量]
            末标识=文件页.get('lastId')
            if not 文件页['hasMore'] or 末标识 is None or 末标识==之后:
                break
            之后=末标识
        for 文件 in 自有:
            客户端.删除(文件.标识)
        return len(自有)

    def 释放全部(自身,连接):
        '删除活动密钥命名空间内全部自有远程文件并清空索引'
        合计=0
        while True:
            删掉个数=自身.回收最旧自有(连接,1000)
            合计+=删掉个数
            if 删掉个数<1000:
                break
        自身.索引.清空(文件作用域(连接))
        return 合计
