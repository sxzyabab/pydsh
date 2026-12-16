'侧栏终端后端的等待阈值。静默时间必须能排得出等待原因'
__all__=['配置','校验配置']

定时器上限=2147483647
安全整数上限=2**53-1

def 读取整数(数据,字段名,缺省,最小,最大):
    '缺省或越界在加载时拒绝'
    数值=缺省 if 字段名 not in 数据 or 数据[字段名] is None else 数据[字段名]
    if type(数值) is not int or 数值<最小 or 数值>最大:
        raise ValueError(字段名+' 必须是 '+str(最小)+' 到 '+str(最大)+' 的整数')
    return 数值

class 终端面板配置:
    '侧栏终端的尺寸、静默阈值，以及是否暴露用户自己的终端'

    def 校验数据(自身,数据=None):
        '静默不能长过超时，否则文档里的等待原因不会出现'
        if 数据 is None:
            数据={}
        if type(数据) is not dict:
            raise ValueError('terminal-panel 配置必须是对象')
        结果={
            'backendType':数据['backendType'] if isinstance(数据.get('backendType'),str) and len(数据['backendType'])>0 else 'shell',
            'cols':读取整数(数据,'cols',160,2,定时器上限),
            'rows':读取整数(数据,'rows',40,1,定时器上限),
            'preferredShells':数据['preferredShells'] if isinstance(数据.get('preferredShells'),list) else [],
            'environment':数据['environment'] if isinstance(数据.get('environment'),dict) else {'PAGER':'cat','GIT_PAGER':'cat'},
            'startupSilenceMs':读取整数(数据,'startupSilenceMs',300,1,定时器上限),
            'startupTimeoutMs':读取整数(数据,'startupTimeoutMs',15000,1,定时器上限),
            'promptSilenceMs':读取整数(数据,'promptSilenceMs',300,1,定时器上限),
            'probeIntervalMs':读取整数(数据,'probeIntervalMs',1000,1,定时器上限),
            'idleSilenceMs':读取整数(数据,'idleSilenceMs',3000,1,定时器上限),
            'timeoutMs':读取整数(数据,'timeoutMs',30000,1,定时器上限),
            'maxReadBytes':读取整数(数据,'maxReadBytes',256*1024,64,安全整数上限),
            'readUserTerminals':数据['readUserTerminals'] if type(数据.get('readUserTerminals')) is bool else True,
        }
        校验配置(结果)
        return 结果

def 校验配置(配置值):
    '三个静默必须各自不大于它后面的截止'
    if 配置值['promptSilenceMs']>配置值['idleSilenceMs']:
        raise ValueError('terminal-panel: promptSilenceMs must not exceed idleSilenceMs')
    if 配置值['idleSilenceMs']>配置值['timeoutMs']:
        raise ValueError('terminal-panel: idleSilenceMs must not exceed timeoutMs')
    if 配置值['startupSilenceMs']>配置值['startupTimeoutMs']:
        raise ValueError('terminal-panel: startupSilenceMs must not exceed startupTimeoutMs')

配置=终端面板配置()
