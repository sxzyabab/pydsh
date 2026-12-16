'上游技能服务：按钉住的提交下载厂商技能文件，并登记入口技能'
import os,re,threading,uuid
from ...依赖.cordis import 服务
from ...工具.超时 import 定时器延迟上限毫秒
from ...工具.主目录路径 import 缓存路径
from ...基础设施.通用工具 import 是否正安全整数
from .异常 import 上游技能错误
from .归档 import 下载技能集,写入文件
from . import 归档

__all__=[
    '上游技能服务','上游技能错误','归档',
]

默认地址=['https://codeload.github.com']
默认超时=120000
钉前缀='skills-'
前言=re.compile(r'^---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)')

class 配置模式:
    '下载前缀与单次超时'
    def 校验数据(自身,数据=None):
        if 数据 is None:
            数据={}
        if not isinstance(数据,dict):
            raise TypeError('upstream-skills 配置必须是对象')
        地址=数据['skillsUrls'] if 'skillsUrls' in 数据 else list(默认地址)
        超时=数据['skillsTimeoutMs'] if 'skillsTimeoutMs' in 数据 else 默认超时
        if not isinstance(地址,list) or len(地址)==0:
            raise ValueError('upstream-skills：skillsUrls 必须至少列出一个 URL')
        for 项 in 地址:
            if not isinstance(项,str) or not 项.startswith('https://') or any(c in 项 for c in ' ?#@'):
                raise ValueError('skillsUrls：'+str(项)+' 不是不含凭据、查询或片段的 HTTPS URL')
        if isinstance(超时,bool) or not 是否正安全整数(超时) or 超时>定时器延迟上限毫秒:
            raise ValueError('upstream-skills：skillsTimeoutMs 必须是正整数')
        return {'skillsUrls':list(地址),'skillsTimeoutMs':int(超时)}

配置=配置模式()

def 读入口(登记项):
    '从入口 SKILL.md 读 name、description、正文'
    原始=open(登记项['entry'],encoding='utf-8').read()
    匹配=前言.match(原始)
    if 匹配 is None:
        raise 上游技能错误(登记项['name']+'：'+登记项['entry']+' 需要带技能名和描述的 YAML frontmatter')
    元={}
    for 行 in 匹配.group(1).splitlines():
        if ':' in 行:
            键,值=行.split(':',1)
            元[键.strip()]=值.strip().strip('"').strip("'")
    名=元.get('name')
    描述=元.get('description')
    if not isinstance(名,str) or not 名 or not isinstance(描述,str) or not 描述:
        raise 上游技能错误(登记项['name']+': '+登记项['entry']+' needs a skill name and a description')
    return {'name':名,'description':描述,'content':原始[匹配.end():].strip()}

class 上游技能提供方:
    '入口技能在钉住目录到位后才列出'
    def __init__(自身,登记项,配置值,控制,日志,配置档=None):
        '入口能读时才有候选；目录由 skillsDir、缓存或配置档决定'
        #登记项、监听和下载标记先落在实例上
        自身.名=登记项['name']
        自身.登记项=登记项
        自身.配置=配置值
        自身.控制=控制
        自身.日志=日志
        自身.监听表=set()
        自身.在下=False
        自身.已剪=False
        #skillsDir、用户缓存或配置档决定钉住目录
        钉=钉前缀+登记项['set']['sha256'][:16]
        技能目录=登记项.get('skillsDir')
        自身.钉目录=None
        if 技能目录 is not None:
            自身.目录=os.path.abspath(技能目录)
            if not os.path.isdir(自身.目录):
                raise 上游技能错误(自身.名+': skillsDir '+技能目录+' is not a directory')
        elif 配置档 is None:
            自身.目录=缓存路径(自身.名,钉)
        else:
            自身.钉目录=os.path.join(配置档['home'] if isinstance(配置档,dict) else 配置档.home,自身.名,配置档['name'] if isinstance(配置档,dict) else 配置档.name)
            自身.目录=os.path.join(自身.钉目录,钉)
        #入口前言合法后才收成候选技能
        入口=读入口(登记项)
        自身.正文=入口['content']
        自身.候选={
            'path':登记项['entry'],
            'name':入口['name'],
            'description':入口['description'],
            'invocation':{'modelInvocable':True,'userInvocable':True},
            'source':'bundled',
            'provider':自身.名,
            'rank':0,
            'locator':登记项['entry'],
            'resourceBase':{'kind':'directory','path':自身.目录},
        }

    @property
    def state(自身):
        if 自身.在下:
            return 'downloading'
        return 'installed' if 自身.已安装() else 'failed'

    def 已安装(自身):
        return os.path.isdir(自身.目录)

    def 列出(自身,选项=None):
        return [自身.候选] if 自身.已安装() else []

    def 获取(自身,候选,选项=None):
        '目录到位才返回带正文的技能'
        if not 自身.已安装():
            return None
        摘要={键:自身.候选[键] for 键 in 自身.候选 if 键 not in ('rank','locator')}
        摘要['content']=自身.正文
        return 摘要

    def watch(自身,监听):
        自身.监听表.add(监听)
        def 停():
            自身.监听表.discard(监听)
        return 停

    def retry(自身):
        if 自身.state!='failed' or 自身.登记项.get('skillsDir') is not None:
            return
        自身.在下=True
        自身._通知()
        def 后台():
            try:
                自身._安装()
                自身.控制.使失效()
            except Exception as 错误:
                if 自身.已安装():
                    自身.控制.使失效()
                elif 自身.日志 is not None:
                    try:
                        自身.日志.warn(自身.名+'：上游技能不可用：'+str(错误))
                    except Exception:
                        pass#日志只是诊断出口；写不出去不能改变技能不可用的处理
            finally:
                自身.在下=False
                自身._通知()
                自身.prune()
        threading.Thread(target=后台,daemon=True).start()

    def prune(自身):
        '已安装后删掉同一缓存里被这次 pin 替换的旧目录'
        if 自身.钉目录 is None or 自身.已剪 or not 自身.已安装():
            return
        自身.已剪=True
        当前=os.path.basename(自身.目录)
        try:
            for 名 in os.listdir(自身.钉目录):
                if 名!=当前 and 名.startswith(钉前缀):
                    路径=os.path.join(自身.钉目录,名)
                    if os.path.isdir(路径):
                        for 根,目录表,文件表 in os.walk(路径,topdown=False):
                            for 文件 in 文件表:
                                os.remove(os.path.join(根,文件))
                            for 目录 in 目录表:
                                os.rmdir(os.path.join(根,目录))
                        os.rmdir(路径)
        except Exception as 错误:
            if 自身.日志 is not None:
                try:
                    自身.日志.warn(自身.名+'：无法删除此钉住所替换的上游技能：'+str(错误))
                except Exception:
                    pass#日志只是诊断出口；删除失败本身已由上面的警告表达

    def _安装(自身):
        def 警告(消息,错误):
            if 自身.日志 is not None:
                try:
                    自身.日志.warn(自身.名+': '+消息+': '+str(错误))
                except Exception:
                    pass#日志只是诊断出口；下载失败仍原样交给调用方
        文件=下载技能集(自身.登记项['set'],自身.配置['skillsUrls'],自身.配置['skillsTimeoutMs'],警告)
        暂存=os.path.join(os.path.dirname(自身.目录),'.'+os.path.basename(自身.目录)+'-'+str(uuid.uuid4()))
        os.makedirs(暂存,exist_ok=True)
        try:
            写入文件(文件,暂存)
            try:
                os.rename(暂存,自身.目录)
            except OSError:
                if not 自身.已安装():
                    raise
        finally:
            if os.path.isdir(暂存):
                for 根,目录表,文件表 in os.walk(暂存,topdown=False):
                    for 文件名 in 文件表:
                        os.remove(os.path.join(根,文件名))
                    for 目录名 in 目录表:
                        os.rmdir(os.path.join(根,目录名))
                try:
                    os.rmdir(暂存)
                except OSError:
                    pass

    def _通知(自身):
        状态=自身.state
        for 监听 in list(自身.监听表):
            监听(状态)

class 上游技能服务(服务):
    '各插件登记入口技能与钉住的上游文件'
    依赖=['skills']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        super().__init__(上下文,'upstreamSkills')
        自身.配置=配置.校验数据(配置值)
        自身._拥有者=上下文

    def 登记(自身,登记项):
        '登记入口技能并开始下载（除非 skillsDir 已给）'
        盒={'provider':None}
        def 构造(控制):
            配置档=自身._拥有者.get('profileContext') if hasattr(自身._拥有者,'get') else None
            盒['provider']=上游技能提供方(
                登记项,自身.配置,控制,
                getattr(自身._拥有者,'logger',None) or getattr(自身._拥有者,'日志',None),
                配置档,
            )
            return 盒['provider']
        拆除=自身._拥有者.skills.登记提供方(构造)
        提供方=盒['provider']
        提供方.retry()
        提供方.prune()
        return {
            'directory':提供方.目录,
            'state':lambda:提供方.state,
            'watch':提供方.watch,
            'retry':提供方.retry,
            'dispose':拆除,
        }

class 上游技能插件:
    '挂上 upstreamSkills 服务'
    依赖=['skills']
    Config=配置

    def __init__(自身,上下文,配置值=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上游技能服务(自身.上下文,自身.配置值)

default=上游技能插件