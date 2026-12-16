'宿主上的 Office 套件。Kit 缺失时服务照常登记，调用以 unavailable 拒绝'
import os,uuid
from ...工具.主目录路径 import 主目录路径
from ...依赖.cordis import 服务
from .异常 import 套件错误
from .定位 import 解析套件模块
__all__=['office套件插件','套件','套件配置','套件错误']

安装提示='本部署未提供 LibreOffice Kit；请按本部署的要求安装或启用后再试。'
整数上限=2147483647
安全整数上限=2**53-1

def 读取正整数(数据,字段名,缺省,最小,最大):
    '缺省、布尔或越界都在加载时拒绝'
    数值=缺省 if 字段名 not in 数据 or 数据[字段名] is None else 数据[字段名]
    if not (type(数值) is int and 最小<=数值<=最大):
        raise ValueError(字段名+' 必须是从 '+str(最小)+' 到 '+str(最大)+' 的整数')
    return 数值

class 套件配置:
    '并发、字体和输出目录。加载前校验，不在调用时补默认'

    def 校验数据(自身,数据=None):
        '路径必须绝对。来源字节预算不得小于单文件上限'
        #输出目录缺省到主目录，并且必须是绝对路径
        if 数据 is None:
            数据={}
        if type(数据) is not dict:
            raise ValueError('office-kit 配置必须是对象')
        输出目录=数据['outputDirectory'] if 'outputDirectory' in 数据 and 数据['outputDirectory'] is not None else 主目录路径('办公套件','输出')
        if not isinstance(输出目录,str) or not os.path.isabs(输出目录):
            raise ValueError('outputDirectory 必须是绝对路径。')
        #来源预算不得小于单文件上限；字体目录里每一项都要是绝对路径
        最大输入=读取正整数(数据,'maxInputBytes',50*1024*1024,1,安全整数上限-1)
        最大来源=读取正整数(数据,'maxSourceBytes',104857600,1,安全整数上限)
        if 最大来源<最大输入:
            raise ValueError('maxSourceBytes 不得小于 maxInputBytes。')
        字体目录=数据.get('fontDirectories')
        if 字体目录 is not None:
            if type(字体目录) is not list or any((not isinstance(路径,str)) or (not os.path.isabs(路径)) for 路径 in 字体目录):
                raise ValueError('fontDirectories 必须包含绝对路径。')
        return {
            'maxConcurrentConversions':读取正整数(数据,'maxConcurrentConversions',2,1,安全整数上限),
            'maxQueuedJobs':读取正整数(数据,'maxQueuedJobs',8,1,安全整数上限),
            'maxReaders':读取正整数(数据,'maxReaders',32,1,安全整数上限),
            'maxSourceBytes':最大来源,
            'maxBackgroundConversions':读取正整数(数据,'maxBackgroundConversions',1,0,安全整数上限),
            'maxCachedEntries':读取正整数(数据,'maxCachedEntries',8,1,安全整数上限),
            'maxCachedBytes':读取正整数(数据,'maxCachedBytes',134217728,1,安全整数上限),
            'maxSourceEntries':读取正整数(数据,'maxSourceEntries',64,1,安全整数上限),
            'outputDirectory':输出目录,
            'outputRetentionMs':读取正整数(数据,'outputRetentionMs',24*60*60*1000,1,整数上限),
            'maxOutputStoreBytes':读取正整数(数据,'maxOutputStoreBytes',512*1024*1024,1,安全整数上限),
            'timeoutMs':读取正整数(数据,'timeoutMs',60000,1,整数上限),
            'maxInputBytes':最大输入,
            'maxOutputBytes':读取正整数(数据,'maxOutputBytes',100*1024*1024,1,安全整数上限-1),
            'maxImageResolution':读取正整数(数据,'maxImageResolution',192,1,整数上限),
            'maxArchiveEntries':读取正整数(数据,'maxArchiveEntries',10000,1,安全整数上限),
            'maxUncompressedBytes':读取正整数(数据,'maxUncompressedBytes',250*1024*1024,1,安全整数上限),
            'fontDirectories':字体目录,
            'maxFontFiles':读取正整数(数据,'maxFontFiles',20000,1,安全整数上限),
            'maxFontFileBytes':读取正整数(数据,'maxFontFileBytes',256*1024*1024,1,安全整数上限),
            'maxLoadedFontBytes':读取正整数(数据,'maxLoadedFontBytes',512*1024*1024,1,安全整数上限),
        }

配置=套件配置()

class 套件(服务):
    '渲染、转换和重算。Kit 缺失时每次调用都重新查找'
    依赖=['fs','session']

    def __init__(自身,上下文,配置值):
        '记下这一代配置。Kit 未接入，配置只做加载期校验，这一代不存'
        super().__init__(上下文,'officeKit')
        del 配置值#加载期已由 套件配置.校验数据 校验，服务侧无消费点
        自身.世代=str(uuid.uuid4())#这一代的身份。原 身份.世代 只是 标识构造 的别名，而 标识构造 原样返回
        自身._报过=set()

    def _缺失(自身,消息,原因):
        '同一种说明在这一代里只记一次'
        键=消息+' '+str(原因)
        if 键 not in 自身._报过:
            自身._报过.add(键)
            自身.ctx.日志.错误(消息,原因)
        return 套件错误(消息+' '+安装提示,原因)

    def _要求套件(自身):
        '没有 Kit 就拒绝。不保留失败的加载，下次还能再找。当前 解析套件模块 恒返回缺失'
        位置=解析套件模块()
        if 位置['种类']=='缺失':
            raise 自身._缺失('未安装 LibreOffice Kit。',位置['错误'])

    def 转换(自身,请求,信号=None):
        '把已授权的 Office 字节转成 PDF。不改源文件'
        自身._要求套件()

    def 渲染图片(自身,请求,信号=None):
        '按页、幻灯片或工作表区域渲染 PNG'
        自身._要求套件()

    def 转换到(自身,请求,信号=None):
        '转成指定格式并放进输出目录'
        自身._要求套件()

    def 重算(自身,请求,信号=None):
        '重算工作簿公式缓存并放进输出目录'
        自身._要求套件()

    def 渲染(自身,工作区范围,路径,优先级,信号=None):
        '按会话文件系统授权读一个文件再转 PDF'
        自身._要求套件()

    def 取世代(自身,信号=None):
        '这一代配置的身份'
        return 自身.世代

class office套件插件:
    '挂上套件服务。Kit 缺失不阻止加载'
    依赖=['fs','session']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        套件(自身.上下文,自身.配置值)

default=office套件插件
