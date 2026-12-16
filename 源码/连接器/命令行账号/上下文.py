'把 CLI 绝对路径写进系统提示的运行时上下文'
import json,os,sys

__all__=['路径上下文字本','登记路径上下文']

插件cli顺序=220#PLUGIN_CLIS

def 路径上下文字本(cli,平台=None):
    '按宿主 shell 方言写绝对路径说明'
    if 平台 is None:
        平台=sys.platform
    产品=cli['product']
    程序=cli['program']
    可执行=cli['executable']
    if 平台=='win32':
        引号="'"+可执行.replace("'","''")+"'"
        行=[产品+' CLI：用调用运算符按绝对路径运行 `'+程序+'`，& '+引号+'；裸名称可能解析到另一份安装，或解析不到。']
        if cli.get('scripts'):
            前缀=os.path.dirname(可执行)+';'
            行.append(产品+' 技能里的脚本按名称调用 `'+程序+'`；只在运行这些脚本的命令开头写 $env:PATH = '+"'"+前缀.replace("'","''")+"'"+' + $env:PATH，不要自己按名称运行 `'+程序+'`。')
        return '\n'.join(行)
    行=[产品+' CLI：按绝对路径运行 `'+程序+'` '+json.dumps(可执行,ensure_ascii=False)+'；裸名称可能解析到另一份安装，或解析不到。']
    if cli.get('scripts'):
        前缀=os.path.dirname(可执行)+':$PATH'
        行.append(产品+' 技能里的脚本按名称调用 `'+程序+'`；只给运行这些脚本的命令加上前缀 PATH='+json.dumps(前缀,ensure_ascii=False)+'，不要 export PATH，也不要自己按名称运行 `'+程序+'`。')
    return '\n'.join(行)

def 登记路径上下文(上下文,名,cli):
    '登记 required 运行时上下文；返回拆除器'
    文本=路径上下文字本(cli)
    就绪=cli.get('ready')
    def 取文本():
        if 就绪 is not None and not 就绪():
            return ''
        return 文本
    return 上下文.systemPrompt.上下文({
        'name':名,
        'order':插件cli顺序,
        'required':True,
        'interpolate':False,
        'text':文本 if 就绪 is None else 取文本,
    })
