'源码检出时用 dotnet 发布 Windows 辅助程序，已安装包则直接使用现成文件'
from __future__ import annotations
lazy import json,os
lazy from ...工具.原子写入 import 写锁工具
lazy from ...子进程.子进程 import 启动规格,三路输入输出,收集模式
__all__=['本机原生架构','原生可执行路径','准备原生可执行文件']

def 本机原生架构(平台:str,架构:str)->str:
    '只接受 Windows 上的 arm64 与 x64'
    if 平台!='win32' or (架构!='arm64' and 架构!='x64'):
        raise RuntimeError('Windows 计算机操作提供方需要 x64 或 ARM64 上的 Windows')
    return 架构

def 原生可执行路径(包根:str,架构:str)->str:
    '安装包里的辅助程序。asar 换成解包目录'
    根=包根.replace('app.asar','app.asar.unpacked') if 'app.asar' in 包根 else 包根
    return os.path.join(根,'native','bin','win-'+架构,'dsh-cua-windows.exe')

def 可执行(路径:str)->str:
    '文件必须存在'
    描述符=os.open(路径,os.O_RDONLY)
    os.close(描述符)
    if not os.access(路径,os.X_OK):
        raise PermissionError('计算机操作的原生可执行文件没有执行权限')
    return 路径

def 判断源码包(包根:str)->bool:
    '仓库根的包名必须是 @deepseek-ai/dsh-root，且路径落在 experimental/cua-windows'
    绝对=os.path.abspath(包根)
    根=os.path.abspath(os.path.join(绝对,'..','..','..'))
    if os.path.join(根,'packages','experimental','cua-windows')!=绝对:
        return False
    try:
        文件=open(os.path.join(根,'package.json'),encoding='utf-8')
        try:
            清单=json.loads(文件.read())
        finally:
            文件.close()
    except FileNotFoundError:
        return False
    return isinstance(清单,dict) and 清单.get('name')=='@deepseek-ai/dsh-root'

def 编译(规格:dict,目录:str)->str:
    'dotnet publish。非零退出带上收集到的诊断'
    原生根=os.path.join(规格['packageRoot'],'native')
    运行时='win-'+规格['architecture']
    句柄=规格['subprocess'].启动(启动规格(
        ('dotnet','publish',os.path.join(原生根,'entry','CuaWindows.csproj'),'--configuration','Release','--runtime',运行时,'--self-contained','true','--output',目录,'-p:EnableWindowsTargeting=true'),
        规格['packageRoot'],
        三路输入输出('ignore',收集模式(65536),收集模式(65536)),
        规格['graceMs'],
    ))
    try:
        句柄.完成.wait()
        结局=句柄.退出事实[0]
        if 结局.退出码!=0 or 结局.信号 is not None:
            诊断=''
            if 句柄.收集 is not None:
                if 句柄.收集.标准输出 is not None:
                    诊断=诊断+(句柄.收集.标准输出.自偏移读取(0).文本 or '')
                if 句柄.收集.标准错误 is not None:
                    诊断=诊断+(句柄.收集.标准错误.自偏移读取(0).文本 or '')
            raise RuntimeError('计算机操作原生准备失败（'+str(结局.退出码)+'，'+str(结局.信号)+'）：'+诊断)
    finally:
        句柄.等待退出()
    return 可执行(os.path.join(目录,'dsh-cua-windows.exe'))

def 构建原生可执行文件(规格:dict)->str:
    '在文件锁里发布，避免两次激活同时写同一个输出目录'
    目录=os.path.join(规格['packageRoot'],'native','bin','win-'+规格['architecture'])
    锁=os.path.join(规格['packageRoot'],'native','.build','compiler')

    def 锁内()->str:
        '持锁发布'
        return 编译(规格,目录)

    return 写锁工具.带文件锁(锁,锁内,{'waitMs':规格['timeoutMs']})

def 准备原生可执行文件(规格:dict)->str:
    '源码包才构建，已安装包只解析现成文件'
    if 判断源码包(规格['packageRoot']):
        return 构建原生可执行文件(规格)
    return 可执行(原生可执行路径(规格['packageRoot'],规格['architecture']))
