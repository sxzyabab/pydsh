'耐久的 DeepSeek 附件到文件标识索引'
from __future__ import annotations
lazy import os,re
lazy from dataclasses import dataclass as 数据类
lazy from hashlib import sha256 as 哈希256#SHA-256 摘要，用于派生作用域
lazy from json import loads as 解码,dumps as 编码,JSONDecodeError as JSON解析错误
lazy from ....工具.原子写入 import 写锁工具,原子替换工具#跨进程写锁与原子写盘
lazy from ....工具.主目录路径 import 主目录路径工具
lazy from ....附件.附件 import 附件标识工具
lazy from .文件标识 import 文件标识工具
lazy from ..异常 import 非法上传索引错误

__all__=['深求文件作用域摘要','深求上传索引','上传记录','上传索引文档','提交结果']#仅中文公开名

格式版本=3#索引文件格式版本，读写两侧都必须是它

@数据类(frozen=True)
class 上传记录:
    '一条耐久的附件到文件标识映射'
    作用域:object
    附件标识:str
    变体标识:object
    文件标识:object
    字节数:int
    创建于:int
    过期于:int

    def 成字典(自身)->dict:
        '落盘时的原键字典'
        return {
            'scope':自身.作用域,
            'attachmentId':自身.附件标识,
            'variantId':自身.变体标识,
            'fileId':自身.文件标识,
            'bytes':自身.字节数,
            'createdAt':自身.创建于,
            'expiresAt':自身.过期于,
        }

    def 可复用(自身,现在:int,刷新边距毫秒:int)->bool:
        '记录剩余寿命是否仍大于刷新边距，单位都是毫秒'
        return 自身.过期于-现在>刷新边距毫秒

@数据类(frozen=True)
class 上传索引文档:
    '整份本地索引'
    格式版本:int
    记录表:tuple

    def 成字典(自身)->dict:
        '落盘时的原键字典，索引文件格式不变'
        return {'formatVersion':自身.格式版本,'records':[记录.成字典() for 记录 in 自身.记录表]}

@数据类(frozen=True)
class 提交结果:
    '锁内提交：记下的映射，以及这次是否由本进程写入'
    记录:object
    接受:bool

作用域正则=re.compile(r'^[0-9a-f]{64}\Z')#作用域是 64 位小写十六进制；行尾用 \Z 对齐 JS 的 $，不放过结尾换行
附件标识正则=re.compile(r'^sha256:[0-9a-f]{64}\Z')#附件标识与变体标识都是 sha256: 加 64 位小写十六进制

def 深求文件作用域摘要(基址:str,密钥:str)->str:
    '由端点与密钥派生不含机密的稳定命名空间摘要，认证头只作哈希输入，不落盘不写日志'
    摘要=哈希256()
    摘要.update(基址.rstrip('/').encode('utf-8'))#端点去掉全部结尾斜杠，同一端点不同写法得到同一作用域
    摘要.update(b'\0')#NUL 分隔端点与密钥，避免两段拼接后产生歧义
    摘要.update(密钥.encode('utf-8'))
    return 文件标识工具.深求文件作用域(摘要.hexdigest())

class 上传索引解析器:
    '索引文本与单条记录的校验，以及唯一键的派生'
    @staticmethod
    def 记录(记录值:object)->上传记录:
        '校验并构造一条耐久映射，任一字段不合法就抛非法上传索引错误'
        if not isinstance(记录值,dict):
            raise 非法上传索引错误('llm-deepseek: 上传索引含有非对象记录')
        for 字段,格式 in (('scope',作用域正则),('attachmentId',附件标识正则),('variantId',附件标识正则)):
            if 字段 not in 记录值 or not isinstance(记录值[字段],str) or 格式.match(记录值[字段]) is None:
                raise 非法上传索引错误('llm-deepseek: 上传索引含有非法记录')
        if 'fileId' not in 记录值 or not isinstance(记录值['fileId'],str) or len(记录值['fileId'])==0:
            raise 非法上传索引错误('llm-deepseek: 上传索引含有非法记录')
        for 字段 in ('bytes','createdAt','expiresAt'):
            if 字段 not in 记录值 or isinstance(记录值[字段],bool) or not isinstance(记录值[字段],int) or 记录值[字段]<0:#bool 是 int 子类要先排除
                raise 非法上传索引错误('llm-deepseek: 上传索引含有非法记录')
        return 上传记录(
            文件标识工具.深求文件作用域(记录值['scope']),
            记录值['attachmentId'],
            附件标识工具.图像变体标识(记录值['variantId']),
            文件标识工具.深求文件标识(记录值['fileId']),
            记录值['bytes'],
            记录值['createdAt'],
            记录值['expiresAt'],
        )

    @staticmethod
    def 唯一键(记录:上传记录)->str:
        '作用域与变体用 NUL 连接成唯一键'
        return 记录.作用域+'\0'+记录.变体标识

    @classmethod
    def 索引(类,文本:str)->上传索引文档:
        '解析整份索引文本，校验格式版本、逐条记录以及 scope 加 variantId 的唯一性'
        try:
            索引值=解码(文本)
        except JSON解析错误 as 错误:
            raise 非法上传索引错误('llm-deepseek: 上传索引不是合法 JSON') from 错误
        if not isinstance(索引值,dict):
            raise 非法上传索引错误('llm-deepseek: 上传索引不是对象')
        if 'formatVersion' not in 索引值 or 索引值['formatVersion']!=格式版本 or 'records' not in 索引值 or not isinstance(索引值['records'],list):
            raise 非法上传索引错误('llm-deepseek: 不支持的上传索引格式')
        记录表=tuple(类.记录(记录项) for 记录项 in 索引值['records'])
        已见键=set()
        for 记录 in 记录表:
            记录键=类.唯一键(记录)
            if 记录键 in 已见键:
                raise 非法上传索引错误('llm-deepseek: 上传索引含有重复映射')
            已见键.add(记录键)
        return 上传索引文档(格式版本,记录表)

class 深求上传索引:
    '本 DSH 主目录内各 DeepSeek 会话共享的原子本地索引'
    def __init__(自身,路径:str|None=None):
        '省略路径则用主目录下 llm-deepseek/files-v3.json，显式路径供测试使用'
        if 路径 is None:
            路径=os.path.join(主目录路径工具.解析主目录(),'llm-deepseek','files-v3.json')
        自身.路径=路径

    def 加载(自身)->上传索引文档:
        '读盘并解析；文件不存在或内容损坏时按上游行为当作空索引，其余读盘错误原样抛出'
        try:
            with open(自身.路径,'r',encoding='utf-8',errors='replace') as 文件:#非法字节替换成 U+FFFD，对齐 Node 的 utf8 解码，不因编码报错
                文本=文件.read()
            return 上传索引解析器.索引(文本)
        except (FileNotFoundError,非法上传索引错误):#只吞这两类，权限等其它错误仍然上抛
            return 上传索引文档(格式版本,())

    def 保存(自身,索引:上传索引文档):
        '原子写回整份索引'
        正文=索引.成字典()
        原子替换工具.原子写文件(自身.路径,编码(正文,ensure_ascii=False,indent=2)+'\n')

    def 获取记录(自身,作用域:object,变体标识:object,现在:int,刷新边距毫秒:int)->上传记录|None:
        '读取一条仍可复用的映射，剩余寿命不足或不存在时返回 None'
        for 记录 in 自身.加载().记录表:
            if 记录.作用域==作用域 and 记录.变体标识==变体标识:
                return 记录 if 记录.可复用(现在,刷新边距毫秒) else None
        return None

    def 提交(自身,候选:上传记录,现在:int,刷新边距毫秒:int)->提交结果:
        '发布已完成的上传；别的进程已发布可复用映射时不写入'
        os.makedirs(os.path.dirname(自身.路径) or '.',exist_ok=True)#锁文件建在索引同目录，父目录必须先存在

        def 在锁内()->提交结果:
            '持跨进程写锁，读改写索引'
            索引=自身.加载()#锁内重新读盘，才能看到其它进程刚发布的内容
            for 记录 in 索引.记录表:
                if 记录.作用域==候选.作用域 and 记录.变体标识==候选.变体标识 and 记录.可复用(现在,刷新边距毫秒):
                    return 提交结果(记录,False)
            记录表=[记录 for 记录 in 索引.记录表
                if 记录.可复用(现在,刷新边距毫秒) and not (记录.作用域==候选.作用域 and 记录.变体标识==候选.变体标识)]#顺带丢掉已过期记录与同键旧记录
            记录表.append(候选)
            自身.保存(上传索引文档(格式版本,tuple(记录表)))
            return 提交结果(候选,True)
        return 写锁工具.带文件锁(自身.路径,在锁内)

    def 移除(自身,作用域:object,变体标识:object,文件号:object):
        '精确移除一条映射，不删并发装上的后继（文件号不同就不删）'
        os.makedirs(os.path.dirname(自身.路径) or '.',exist_ok=True)#锁文件建在索引同目录，父目录必须先存在

        def 在锁内():
            '持跨进程写锁，过滤掉精确命中的一条'
            索引=自身.加载()#锁内重新读盘
            记录表=[记录 for 记录 in 索引.记录表
                if not (记录.作用域==作用域 and 记录.变体标识==变体标识 and 记录.文件标识==文件号)]
            if len(记录表)!=len(索引.记录表):#确有记录被移除才写盘，避免无谓改写
                自身.保存(上传索引文档(格式版本,tuple(记录表)))
        写锁工具.带文件锁(自身.路径,在锁内)

    def 清空(自身,作用域:object):
        '移除一个远程命名空间的全部本地映射'
        os.makedirs(os.path.dirname(自身.路径) or '.',exist_ok=True)#锁文件建在索引同目录，父目录必须先存在

        def 在锁内():
            '持跨进程写锁，按作用域过滤'
            索引=自身.加载()#锁内重新读盘
            记录表=[记录 for 记录 in 索引.记录表 if 记录.作用域!=作用域]
            if len(记录表)!=len(索引.记录表):#确有记录被移除才写盘
                自身.保存(上传索引文档(格式版本,tuple(记录表)))
        写锁工具.带文件锁(自身.路径,在锁内)
