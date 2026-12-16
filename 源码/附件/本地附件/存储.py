'内容寻址的本地附件。只有本进程写这些文件'
import errno,os,re,uuid
from dataclasses import dataclass as 数据类
from ...基础设施.通用工具 import 摘要十六进制
from ..附件 import 附件标识
from ..附件 import 附件错误,图像准入错误,附件不存在
from ..附件 import 图像附件引用,已存储图像
from .图像 import 检测图像,探测图像
from .规范化 import 规范化图像
__all__=['已准备图像','规范化图像路径','校验图像文件','准备图像文件','提交已准备图像文件','保存图像文件','读取图像文件','读入图像引用']

@数据类
class 已准备图像:
    '已经规范化、尚未落盘的一张图'
    数据:bytes
    引用:图像附件引用

标识模式=re.compile(r'^sha256:([a-f0-9]{64})$')
耐久主目录=set()

def _显示名(值):
    '丢掉目录，只留最后一段，并去掉控制字符'
    if 值 is None:
        return None
    叶=值[max(值.rfind('/'),值.rfind('\\'))+1:]
    清理=''.join(字符 for 字符 in 叶 if ord(字符)>=32 and ord(字符)!=127).strip()[:255]
    return None if 清理=='' else 清理

def 读入图像引用(引用):
    '把线上字段的图像引用收成本包对象。跨包进来的引用只有 dict 一种形状'
    原始维度=引用['originalDimensions'] if 'originalDimensions' in 引用 else None
    return 图像附件引用(
        引用['attachmentId'],
        引用['mediaType'],
        引用['bytes'],
        引用['width'],
        引用['height'],
        引用['name'] if 'name' in 引用 else None,
        原始维度['width'] if 原始维度 is not None else None,
        原始维度['height'] if 原始维度 is not None else None,
    )

def _确保引用(引用):
    '引用标识必须是 sha256 加 64 位十六进制。引用来自会话日志，格式不对说明已存数据坏了'
    匹配=标识模式.match(str(引用.附件标识))
    if 匹配 is None:
        raise 附件错误('附件标识必须是 sha256: 加 64 位十六进制，实际是 '+str(引用.附件标识))
    return 匹配.group(1)

def 规范化图像路径(根,引用):
    '按摘要前两位分桶的绝对路径'
    摘要=_确保引用(引用)
    return os.path.join(根,'objects',摘要[:2],摘要)

def _检查元数据(数据,声明媒体类型,限额):
    '空图拒绝。声明类型必须和字节一致'
    if len(数据)==0:
        raise 图像准入错误('图像是空的')
    检测结果=检测图像(数据,限额.最大像素,限额.最大边长)
    if 检测结果.媒体类型!=声明媒体类型:
        raise 图像准入错误(
            f'声明的图像类型 {声明媒体类型} 与字节实际的 {检测结果.媒体类型} 不符'
        )
    return 检测结果

def 校验图像文件(输入,限额,策略):
    '走完规范化，但不写盘'
    准备图像文件(输入,限额,策略)

def 准备图像文件(输入,限额,策略):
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

def _同步目录(路径):
    '让目录项耐久。Windows 靠文件系统日志，这里不刷'
    if os.name=='nt':
        return
    描述符=os.open(路径,os.O_RDONLY)
    try:
        os.fsync(描述符)
    finally:
        os.close(描述符)

def _确保耐久目录(路径,边界):
    '创建私有目录，并把新建的目录项同步到给定边界'
    目标=os.path.abspath(路径)
    停止=os.path.abspath(边界)
    os.makedirs(目标,mode=0o700,exist_ok=True)
    os.chmod(目标,0o700)
    层级=目标
    while 层级!=停止:
        父=os.path.dirname(层级)
        _同步目录(父)
        if 父==层级:
            return
        层级=父

def _确保耐久主目录(路径):
    '本进程对这个主目录只证明一次耐久'
    主目录=os.path.abspath(路径)
    if 主目录 not in 耐久主目录:
        根=os.path.splitdrive(主目录)[0]+os.sep if os.name=='nt' else os.sep
        _确保耐久目录(主目录,根)
        耐久主目录.add(主目录)
    return 主目录

def 提交已准备图像文件(根,已准备):
    '先写入临时文件，再硬链接到按摘要命名的对象。内容已在就核对，不一致则拒绝'
    #写盘之前先确认备好的字节和引用是同一份
    字节=已准备.数据
    摘要=_确保引用(已准备.引用)
    if 摘要十六进制(字节)!=摘要 or len(字节)!=已准备.引用.字节数:
        raise 附件错误('备好的附件字节与它的引用不符')

    #桶和暂存目录先耐久，再写临时文件
    桶=os.path.join(根,'objects',摘要[:2])
    暂存=os.path.join(根,'tmp')
    边界=_确保耐久主目录(os.path.dirname(os.path.dirname(os.path.abspath(根))))
    _确保耐久目录(桶,边界)
    _确保耐久目录(暂存,边界)
    临时=os.path.join(暂存,str(uuid.uuid4()))
    目标=规范化图像路径(根,已准备.引用)
    #硬链接撞上已有对象时核对摘要，其它失败删掉临时文件
    try:
        标志=os.O_CREAT|os.O_EXCL|os.O_WRONLY|(os.O_BINARY if os.name=='nt' else 0)
        描述符=os.open(临时,标志,0o600)
        try:
            已写字节=0
            while 已写字节<len(字节):
                已写字节+=os.write(描述符,字节[已写字节:])
            os.fsync(描述符)
        finally:
            os.close(描述符)
        try:
            os.link(临时,目标)
        except OSError as 错误:
            if 错误.errno!=errno.EEXIST:
                raise
            现有=open(目标,'rb').read()
            if 摘要十六进制(现有)!=摘要:
                raise 附件错误('已存附件未通过完整性校验')
        try:
            os.unlink(临时)
        except OSError:
            pass
        os.chmod(目标,0o400)
        _同步目录(桶)
        _同步目录(os.path.join(根,'objects'))
    except 附件错误:
        raise
    except BaseException as 错误:
        try:
            os.unlink(临时)
        except OSError:
            pass
        raise 附件错误('无法持久化图像附件') from 错误
    return 已准备.引用

def 保存图像文件(根,输入,限额,策略):
    '规范化一次然后发布'
    return 提交已准备图像文件(根,准备图像文件(输入,限额,策略))

def 读取图像文件(根,引用):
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
