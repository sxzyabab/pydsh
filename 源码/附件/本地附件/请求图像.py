'模型请求用的确定性缓存图像'
import os,uuid
from ...基础设施.通用工具 import 紧凑json编码,摘要十六进制
from io import BytesIO
from ..附件 import 图像变体标识
from ..附件 import 附件错误
from ..附件 import 请求图像附件
from .编码 import WEBP编码力度,图像编码质量阶梯,耗尽编码,栅格字节,编码首个不超限,编码阶梯
from .图像 import 探测图像,检测图像,编码alpha是否兼容
from .锐化 import 获取锐化
__all__=['请求图像变换版本','请求图像变体标识','读取请求图像文件']

请求图像变换版本='request-image-v6'

def _检查正整数(值,名称):
    '宽、高和字节预算都必须是正整数。布尔不算'
    if isinstance(值,bool) or not isinstance(值,int) or 值<=0:
        raise ValueError(名称+' 必须是正整数')

def _验证目标(目标):
    '三个目标字段都要是正整数'
    _检查正整数(目标.宽度,'图像请求宽度')
    _检查正整数(目标.高度,'图像请求高度')
    _检查正整数(目标.最大字节,'图像请求 maxBytes')

def _描述符(附件引用,目标):
    '变体身份覆盖的字段。键序参与哈希，不能换'
    return 紧凑json编码({
        'transformVersion':请求图像变换版本,
        'attachmentId':附件引用.附件标识,
        'targetWidth':目标.宽度,
        'targetHeight':目标.高度,
        'encodedByteBudget':目标.最大字节,
        'encoding':{
            'webpQualities':list(图像编码质量阶梯),
            'webpEffort':WEBP编码力度,
            'jpegQualities':list(图像编码质量阶梯),
            'order':['alpha:webp','opaque:jpeg'],
            'colourspace':'srgb',
        },
    })

def 请求图像变体标识(附件引用,目标):
    '由附件标识、目标和固定编码参数算出的身份'
    return 图像变体标识('sha256:'+摘要十六进制(_描述符(附件引用,目标)))

def _源管线(已存储):
    '把已验证字节打开成 sRGB 图像'
    图像=获取锐化().open(BytesIO(已存储.数据))
    if 图像.mode not in ('RGB','RGBA'):
        图像=图像.convert('RGBA' if 'A' in 图像.mode else 'RGB')
    return 图像

def _管线(已存储,目标):
    '只缩源图的长边。短边留给编码器按路由的预测去推'
    图像=_源管线(已存储)
    重采样=获取锐化().Resampling.LANCZOS
    引用=已存储.引用
    if 引用.宽度>=引用.高度:
        图像.thumbnail((目标.宽度,引用.高度),重采样)
    else:
        图像.thumbnail((引用.宽度,目标.高度),重采样)
    return 图像

def _创建请求图像(已存储,目标,有alpha):
    '目标不小于源、字节也不超预算时直接用原字节'
    引用=已存储.引用
    if 目标.宽度>=引用.宽度 and 目标.高度>=引用.高度 and len(已存储.数据)<=目标.最大字节:
        return 栅格字节(已存储.数据,引用.媒体类型,引用.宽度,引用.高度,有alpha)
    编码结果=编码首个不超限(编码阶梯(_管线(已存储,目标),有alpha),目标.最大字节)
    return 编码结果.最小 if isinstance(编码结果,耗尽编码) else 编码结果

def _缓存路径(根,摘要):
    '请求图像按摘要前两位分桶'
    return os.path.join(根,'request-images',摘要[:2],摘要)

def _读取缓存(路径,目标,期望alpha):
    '缓存必须仍是 8 位 sRGB，并且不大于目标'
    try:
        文件=open(路径,'rb')
        try:
            数据=文件.read()
        finally:
            文件.close()
    except FileNotFoundError:
        return None
    except OSError:
        return None
    检测结果=探测图像(数据)
    if (检测结果.深度!='uchar' or 检测结果.色彩空间!='srgb'
            or 检测结果.宽度>目标.宽度 or 检测结果.高度>目标.高度
            or not 编码alpha是否兼容(期望alpha,检测结果)):
        return None
    return 栅格字节(数据,检测结果.媒体类型,检测结果.宽度,检测结果.高度,检测结果.有alpha)

def _验证请求图像(图像,期望alpha):
    '重编码的结果必须和检测出的 8 位 sRGB 事实一致'
    检测结果=检测图像(图像.数据)
    if (检测结果.深度!='uchar' or 检测结果.色彩空间!='srgb'
            or 检测结果.宽度!=图像.宽度 or 检测结果.高度!=图像.高度
            or 检测结果.媒体类型!=图像.媒体类型
            or not 编码alpha是否兼容(期望alpha,检测结果)):
        raise 附件错误('编码出的模型请求图像与它已核实的 8 位 sRGB 元数据不符（这是编码器缺陷）')
    return 栅格字节(图像.数据,图像.媒体类型,图像.宽度,图像.高度,检测结果.有alpha)

def _写入缓存(路径,数据):
    '先写临时文件，再原子替换到缓存路径'
    os.makedirs(os.path.dirname(路径),mode=0o700,exist_ok=True)
    临时=路径+'.'+str(uuid.uuid4())+'.tmp'
    try:
        标志=os.O_CREAT|os.O_EXCL|os.O_WRONLY|(os.O_BINARY if os.name=='nt' else 0)
        描述符=os.open(临时,标志,0o600)
        try:
            已写字节=0
            while 已写字节<len(数据):
                已写字节+=os.write(描述符,数据[已写字节:])
        finally:
            os.close(描述符)
        os.replace(临时,路径)
    finally:
        try:
            os.unlink(临时)
        except OSError:
            pass

def 读取请求图像文件(根,已存储,目标):
    '缓存命中就用缓存。原字节能直接当请求版本时不写缓存'
    _验证目标(目标)
    源=探测图像(已存储.数据)
    变体标识=请求图像变体标识(已存储.引用,目标)
    摘要=str(变体标识)[len('sha256:'):]
    路径=_缓存路径(根,摘要)
    缓存=_读取缓存(路径,目标,源.有alpha)
    新建=_创建请求图像(已存储,目标,源.有alpha) if 缓存 is None else None
    if 缓存 is not None:
        版本=缓存
    elif 新建.数据 is 已存储.数据:
        版本=栅格字节(新建.数据,新建.媒体类型,新建.宽度,新建.高度,源.有alpha)
    else:
        版本=_验证请求图像(新建,源.有alpha)
    if 缓存 is None and 版本.数据 is not 已存储.数据:
        _写入缓存(路径,版本.数据)
    return 请求图像附件(变体标识,已存储.引用,版本.数据,版本.媒体类型,len(版本.数据),版本.宽度,版本.高度,版本.有alpha)
