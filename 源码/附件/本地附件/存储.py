'内容寻址的本地附件。只有本进程写这些文件'
from __future__ import annotations
import errno,hashlib,os,re,uuid
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 摘要十六进制,建私有目录
from ..附件 import 附件标识
from ..附件 import 附件错误,图像准入错误,附件不存在
from ..附件 import 图像附件引用,已存储图像,文件附件引用
from .图像 import 检测图像,探测图像
from .规范化 import 规范化图像
if 仅类型检查:
    from ..附件 import 保存图像附件,保存文件附件,保存文件流附件,图像附件限额,规范化策略
    from .图像 import 已检测图像
__all__=[
    '已准备图像','规范化图像路径','校验图像文件','准备图像文件','提交已准备图像文件','保存图像文件','读取图像文件',
    '文件叶名','已存文件路径','保存文件原样','保存文件流原样','读取文件流原样',
]

@数据类(frozen=True)
class 已准备图像:
    '已经规范化、尚未落盘的一张图'
    数据:bytes
    引用:图像附件引用

标识模式=re.compile(r'^sha256:([a-f0-9]{64})$')
耐久主目录=set()

def _显示名(值:str|None)->str|None:
    '丢掉目录，只留最后一段，并去掉控制字符'
    if 值 is None:
        return None
    叶=值[max(值.rfind('/'),值.rfind('\\'))+1:]
    清理=''.join(字符 for 字符 in 叶 if ord(字符)>=32 and ord(字符)!=127).strip()[:255]
    return None if 清理=='' else 清理

def _确保引用(引用:图像附件引用)->str:
    '引用标识必须是 sha256 加 64 位十六进制。引用来自会话日志，格式不对说明已存数据坏了'
    匹配=标识模式.match(str(引用.附件标识))
    if 匹配 is None:
        raise 附件错误('附件标识必须是 sha256: 加 64 位十六进制，实际是 '+str(引用.附件标识))
    return 匹配.group(1)

def 规范化图像路径(根:str,引用:图像附件引用)->str:
    '按摘要前两位分桶的绝对路径'
    摘要=_确保引用(引用)
    return os.path.join(根,'objects',摘要[:2],摘要)

def _检查元数据(数据:bytes,声明媒体类型:str,限额:图像附件限额)->已检测图像:
    '空图拒绝。声明类型必须和字节一致'
    if len(数据)==0:
        raise 图像准入错误('图像是空的')
    检测结果=检测图像(数据,限额.最大像素,限额.最大边长)
    if 检测结果.媒体类型!=声明媒体类型:
        raise 图像准入错误(
            f'声明的图像类型 {声明媒体类型} 与字节实际的 {检测结果.媒体类型} 不符'
        )
    return 检测结果

def 校验图像文件(输入:保存图像附件,限额:图像附件限额,策略:规范化策略):
    '走完规范化，但不写盘'
    准备图像文件(输入,限额,策略)

def 准备图像文件(输入:保存图像附件,限额:图像附件限额,策略:规范化策略)->已准备图像:
    '解码并规范化。缩小过的图记下原来的宽高'
    数据=输入.数据
    if len(数据)>限额.单图最大字节:
        raise 图像准入错误(
            f'单张图像不能超过 {限额.单图最大字节} 字节，这张是 {len(数据)} 字节'
        )
    检测结果=_检查元数据(数据,输入.媒体类型,限额)
    规范化=规范化图像(数据,检测结果,策略)
    摘要=摘要十六进制(规范化.数据)
    名字=_显示名(输入.名称)
    已缩小=检测结果.宽度!=规范化.宽度 or 检测结果.高度!=规范化.高度
    引用=图像附件引用(
        附件标识(f'sha256:{摘要}'),规范化.媒体类型,len(规范化.数据),规范化.宽度,规范化.高度,名字,
        检测结果.宽度 if 已缩小 else None,检测结果.高度 if 已缩小 else None,
    )
    return 已准备图像(规范化.数据,引用)

def _同步目录(路径:str):
    '让目录项耐久。Windows 靠文件系统日志，这里不刷'
    if os.name=='nt':
        return
    描述符=os.open(路径,os.O_RDONLY)
    try:
        os.fsync(描述符)
    finally:
        os.close(描述符)

def _确保耐久目录(路径:str,边界:str):
    '创建私有目录，并把新建的目录项同步到给定边界'
    目标=os.path.abspath(路径)
    停止=os.path.abspath(边界)
    建私有目录(目标)
    if os.name!='nt':
        os.chmod(目标,0o700)#umask 之后仍要是只有本用户能进的目录；Windows 上 chmod 没有目录 ACL 语义
    层级=目标
    while 层级!=停止:
        父=os.path.dirname(层级)
        _同步目录(父)
        if 父==层级:
            return
        层级=父

def _确保耐久主目录(路径:str)->str:
    '本进程对这个主目录只证明一次耐久'
    主目录=os.path.abspath(路径)
    if 主目录 not in 耐久主目录:
        根=os.path.splitdrive(主目录)[0]+os.sep if os.name=='nt' else os.sep
        _确保耐久目录(主目录,根)
        耐久主目录.add(主目录)
    return 主目录

def _文件摘要(路径:str)->str:
    '按块计算已落盘文件的 sha256，不把整份读进内存'
    摘要器=hashlib.sha256()
    with open(路径,'rb') as 文件:
        while True:
            字节块=文件.read(65536)
            if len(字节块)==0:
                break
            摘要器.update(字节块)
    return 摘要器.hexdigest()

def _删临时(路径:str):
    '临时名已经不在时不算失败，其它删除失败向上抛'
    try:
        os.unlink(路径)
    except FileNotFoundError:
        return

def _失败删临时(路径:str):
    '已经要抛错时的清理：删不掉也不能盖住原错误'
    try:
        _删临时(路径)
    except OSError:
        pass

def _准备暂存(根:str)->str:
    '确保暂存目录可用，返回暂存目录路径'
    暂存=os.path.join(根,'tmp')
    try:
        边界=_确保耐久主目录(os.path.dirname(os.path.dirname(os.path.abspath(根))))
        _确保耐久目录(暂存,边界)
    except OSError as 错误:
        raise 附件错误('无法持久化附件') from 错误
    return 暂存

def _发布对象(根:str,目标:str,数据:bytes,摘要:str):
    '暂存、硬链接、核对摘要后把对象标成只读'
    暂存=_准备暂存(根)
    临时=os.path.join(暂存,str(uuid.uuid4()))
    try:
        标志=os.O_CREAT|os.O_EXCL|os.O_WRONLY|(os.O_BINARY if os.name=='nt' else 0)
        描述符=os.open(临时,标志,0o600)
        try:
            已写字节=0
            while 已写字节<len(数据):
                已写字节+=os.write(描述符,数据[已写字节:])
            os.fsync(描述符)
        finally:
            os.close(描述符)
        _链接并耐久(根,临时,目标,摘要)
    except 附件错误:
        _失败删临时(临时)
        raise
    except OSError as 错误:
        _失败删临时(临时)
        raise 附件错误('无法持久化附件') from 错误

def _链接并耐久(根:str,临时:str,目标:str,摘要:str):
    '硬链接到目标。已存在则按块核对摘要，然后去掉临时名并同步到根'
    父目录=os.path.dirname(目标)
    边界=_确保耐久主目录(os.path.dirname(os.path.dirname(os.path.abspath(根))))
    _确保耐久目录(父目录,边界)
    try:
        os.link(临时,目标)
    except OSError as 错误:
        if 错误.errno!=errno.EEXIST:
            raise
        if _文件摘要(目标)!=摘要:
            raise 附件错误('已存附件未通过完整性校验')
    _删临时(临时)
    os.chmod(目标,0o400)
    停止=os.path.abspath(根)
    层级=父目录
    while 层级!=停止:
        _同步目录(层级)
        上层=os.path.dirname(层级)
        if 上层==层级:
            break
        层级=上层

def 提交已准备图像文件(根:str,已准备:已准备图像)->图像附件引用:
    '先写入临时文件，再硬链接到按摘要命名的对象。内容已在就核对，不一致则拒绝'
    字节=已准备.数据
    摘要=_确保引用(已准备.引用)
    if 摘要十六进制(字节)!=摘要 or len(字节)!=已准备.引用.字节数:
        raise 附件错误('备好的附件字节与它的引用不符')
    _发布对象(根,规范化图像路径(根,已准备.引用),字节,摘要)
    return 已准备.引用

def 保存图像文件(根:str,输入:保存图像附件,限额:图像附件限额,策略:规范化策略)->图像附件引用:
    '规范化一次然后发布'
    return 提交已准备图像文件(根,准备图像文件(输入,限额,策略))

def 读取图像文件(根:str,引用:图像附件引用)->已存储图像:
    '读回字节，再核对照摘要、类型、长度和尺寸'
    摘要=_确保引用(引用)
    try:
        with open(规范化图像路径(根,引用),'rb') as 文件:
            数据=文件.read()
    except FileNotFoundError as 错误:
        raise 附件不存在('附件对象不存在：'+str(引用.附件标识)) from 错误
    except OSError as 错误:
        raise 附件错误('无法读取图像附件') from 错误
    if 摘要十六进制(数据)!=摘要:
        raise 附件错误('已存储的附件未通过完整性校验')
    元数据=探测图像(数据)
    if (元数据.媒体类型!=引用.媒体类型 or len(数据)!=引用.字节数
        or 元数据.宽度!=引用.宽度 or 元数据.高度!=引用.高度):
        raise 附件错误('已存附件的元数据与它的引用不符')
    return 已存储图像(引用,数据)

窗口设备名=re.compile(r'^(?:con|prn|aux|nul|com[1-9]|lpt[1-9])$',re.IGNORECASE)

def _是窗口设备名(名称:str)->bool:
    'Windows 保留设备名不能当文件叶名'
    点位置=名称.find('.')
    主干=名称 if 点位置<0 else 名称[:点位置]
    主干=主干.rstrip('. ')
    return 窗口设备名.fullmatch(主干) is not None

def _utf8前缀(文本:str,最大字节:int)->str:
    '按 UTF-8 字节截到上限，不切断码点'
    已用=0
    前缀=''
    for 字符 in 文本:
        编码块=字符.encode('utf-8')
        if 已用+len(编码块)>最大字节:
            break
        前缀+=字符
        已用+=len(编码块)
    return 前缀

def 文件叶名(值:str|None)->str:
    '去掉路径和非法字符，得到各平台都能落盘的叶名'
    if 值 is None:
        return 'file'
    叶名=值[max(值.rfind('/'),值.rfind('\\'))+1:]
    清理=''.join('_' if 字符 in '<>:"|?*' else 字符 for 字符 in 叶名 if ord(字符)>=32 and ord(字符)!=127)
    清理=清理.strip().rstrip('. ')
    if _是窗口设备名(清理):
        清理='_'+清理
    清理=_utf8前缀(清理,255).rstrip('. ')
    if 清理=='' or 清理=='.' or 清理=='..':
        return 'file'
    return 清理

def _确保文件引用(引用:文件附件引用)->str:
    '文件引用的摘要和叶名都必须合法'
    匹配=标识模式.match(str(引用.附件标识))
    if 匹配 is None or 引用.名称!=文件叶名(引用.名称):
        raise 附件错误('文件附件引用不合法')
    return 匹配.group(1)

def 已存文件路径(根:str,引用:文件附件引用)->str:
    '摘要目录下保留叶名，路径以真实文件名结尾'
    摘要=_确保文件引用(引用)
    return os.path.join(根,'files',摘要[:2],摘要,引用.名称)

def _文件对象路径(根:str,摘要:str)->str:
    '同一摘要的规范对象路径，与显示名无关'
    return os.path.join(根,'file-objects',摘要[:2],摘要)

def _发布别名(根:str,源路径:str,目标:str,摘要:str):
    '给已有对象再挂一个硬链接名。源对象留下，不删'
    父目录=os.path.dirname(目标)
    边界=_确保耐久主目录(os.path.dirname(os.path.dirname(os.path.abspath(根))))
    _确保耐久目录(父目录,边界)
    try:
        os.link(源路径,目标)
    except OSError as 错误:
        if 错误.errno!=errno.EEXIST:
            raise
        if _文件摘要(目标)!=摘要:
            raise 附件错误('已存附件未通过完整性校验')
    os.chmod(目标,0o400)
    停止=os.path.abspath(根)
    层级=父目录
    while 层级!=停止:
        _同步目录(层级)
        上层=os.path.dirname(层级)
        if 上层==层级:
            break
        层级=上层

def 保存文件原样(根:str,输入:保存文件附件)->文件附件引用:
    '按原字节提交一份文件'
    摘要=摘要十六进制(输入.数据)
    引用=文件附件引用(附件标识(f'sha256:{摘要}'),文件叶名(输入.名称),len(输入.数据))
    对象=_文件对象路径(根,摘要)
    _发布对象(根,对象,输入.数据,摘要)
    _发布别名(根,对象,已存文件路径(根,引用),摘要)
    return 引用

def 保存文件流原样(根:str,输入:保存文件流附件)->文件附件引用:
    '按块写入暂存，不把整份文件收进内存'
    名称=文件叶名(输入.名称)
    暂存=_准备暂存(根)
    临时=os.path.join(暂存,str(uuid.uuid4()))
    摘要器=hashlib.sha256()
    字节数=0
    try:
        标志=os.O_CREAT|os.O_EXCL|os.O_WRONLY|(os.O_BINARY if os.name=='nt' else 0)
        描述符=os.open(临时,标志,0o600)
        try:
            for 字节块 in 输入.数据:
                摘要器.update(字节块)
                已写字节=0
                while 已写字节<len(字节块):
                    已写字节+=os.write(描述符,字节块[已写字节:])
                字节数+=len(字节块)
            os.fsync(描述符)
        finally:
            os.close(描述符)
        摘要=摘要器.hexdigest()
        对象=_文件对象路径(根,摘要)
        _链接并耐久(根,临时,对象,摘要)
        引用=文件附件引用(附件标识(f'sha256:{摘要}'),名称,字节数)
        _发布别名(根,对象,已存文件路径(根,引用),摘要)
        return 引用
    except 附件错误:
        _失败删临时(临时)
        raise
    except OSError as 错误:
        _失败删临时(临时)
        raise 附件错误('无法持久化文件附件') from 错误

def 读取文件流原样(根:str,引用:文件附件引用):
    '按块读回原字节，读完后核对长度和摘要'
    摘要=_确保文件引用(引用)
    路径=已存文件路径(根,引用)
    摘要器=hashlib.sha256()
    字节数=0
    try:
        with open(路径,'rb') as 文件:
            while True:
                字节块=文件.read(65536)
                if len(字节块)==0:
                    break
                摘要器.update(字节块)
                字节数+=len(字节块)
                yield 字节块
    except FileNotFoundError as 错误:
        raise 附件不存在('文件附件对象不存在') from 错误
    except OSError as 错误:
        raise 附件错误('无法读取文件附件') from 错误
    if 字节数!=引用.字节数 or 摘要器.hexdigest()!=摘要:
        raise 附件错误('已存文件附件未通过完整性校验')

