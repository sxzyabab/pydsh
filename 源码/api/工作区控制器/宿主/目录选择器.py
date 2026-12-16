'宿主目录选择的远程拥有者。能力不够的动词直接拒绝，不拿另一种能力去近似'
from ....依赖.cordis import 服务
from ..异常 import 远程错误,浏览失败,可取消失败

__all__=['目录选择器控制器']

def 单段名称合格(名称):
    '目录名必须是不含分隔符的一段，既不能空白也不能是点段'
    if not isinstance(名称,str):
        return False
    修剪=名称.strip()
    return len(修剪)>0 and 修剪!='.' and 修剪!='..' and '/' not in 名称 and '\\' not in 名称


class 目录选择器控制器(服务):
    '把 ctx.directoryPicker 投影成 directoryPicker 命名空间的线路动词'
    依赖=['directoryPicker']#抽象目录选择缝

    def __init__(自身,上下文,配置=None):
        '以 directoryPickerController 登记。配置由加载器传入，本服务不读它'
        super().__init__(上下文,'directoryPickerController')

    def pick(自身,信号):
        '打开宿主系统选择器。取消时返回空。信号是调用方寿命'
        能力=自身.要求能力('native','pick')#必须是原生选择
        try:
            return 能力.pick(None)
        except Exception as 错误:
            raise 可取消失败(错误,信号,'目录选择已中止','目录选择失败')

    def list(自身,路径,信号):
        '列一层目录。路径省略时列家目录。信号中止后端扫描'
        能力=自身.要求能力('browse','list')#必须能浏览
        try:
            return 能力.list(路径,None)#这一层和祖先
        except Exception as 错误:
            raise 可取消失败(错误,信号,'目录列举已中止')

    def createDirectory(自身,路径,名称):
        '在已有父目录下创建一个单段、非空白的子目录'
        if not 单段名称合格(名称) or not isinstance(路径,str):
            raise 远程错误(
                'gateway/bad-request',
                'host.createDirectory 的载荷非法',
                {'issues':[{'message':'host.createDirectory 需要一个非空白的单段路径名'}]},
            )
        能力=自身.要求能力('browse','createDirectory')
        try:
            return 能力.createDirectory(路径,名称)#新目录绝对路径
        except Exception as 错误:
            raise 浏览失败(错误)

    def 要求能力(自身,种类,方法名):
        '返回这个动词需要的能力。当前后端种类不对则 directory-picker/unavailable'
        能力=自身.ctx.directoryPicker.capability()
        if 能力.kind!=种类:
            raise 远程错误(
                'directory-picker/unavailable',
                'directoryPicker.'+方法名+' 需要 '+种类+' 能力；已组合的选择器提供的是 "'+str(能力.kind)+'"',
                {'capability':能力.kind},
            )
        return 能力
