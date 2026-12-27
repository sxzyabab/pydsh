'''对话块。一块持有自己的行、折叠状态与渲染缓存，绘制层只读它'''
from __future__ import annotations
import json,time
from dataclasses import dataclass as 数据类
from ..绘制.视觉 import 字形,间距
from ..绘制.宽度 import 宽度工具

__all__=['块','用户块','助手块','工具块','待办块','通知块','转场块',
    '显示密度','内容块工具','工具参数工具','正文排版工具','写类工具']

关键键=('file_path','path','pattern','command','cmd','query','url','description','prompt')
预览头行=6
预览尾行=6
全文上限行=400

写类工具=('edit','write','apply_patch','str_replace_editor','create_file')
读类工具=('read','glob','grep','listdir','list_dir','ls','read_image')
执行工具=('bash','powershell','bash_persistent','pwsh_persistent','run_code')
网络工具前缀=('web','http','mcp__')

@数据类(frozen=True)
class 显示密度:
    '一帧的显示密度：是否展开推理，是否紧凑'
    显示推理:bool=False
    紧凑:bool=False

    def 改显示推理(自身,显示:bool)->显示密度:
        '换掉推理显示开关，其余不变'
        return 显示密度(显示,自身.紧凑)

    def 改紧凑(自身,紧凑:bool)->显示密度:
        '换掉紧凑开关，其余不变'
        return 显示密度(自身.显示推理,紧凑)

class 内容块工具:
    '模型消息里内容块列表的取值'
    @staticmethod
    def 取文本(内容块列表:list)->str:
        '拼出内容里的文本，跳过工具调用与图像'
        片段=[]
        for 块 in 内容块列表:
            if 块.get('type')=='text' and isinstance(块.get('text'),str):
                片段.append(块['text'])
        return ''.join(片段)

    @staticmethod
    def 取推理(内容块列表:list)->str:
        '拼出内容里的推理块。回灌时推理只能从消息体里拿，流帧早就不在了'
        片段=[]
        for 块 in 内容块列表:
            if 块.get('type')=='reasoning' and isinstance(块.get('text'),str):
                片段.append(块['text'])
        return ''.join(片段)

class 工具参数工具:
    '工具名与参数摘要在界面上怎么显示'
    @staticmethod
    def 摘要(名字:str,原始参数:object)->str:
        '把工具参数压成一行关键字段。认不出就原样转文本'
        参数=原始参数
        if isinstance(参数,str):
            try:
                参数=json.loads(参数)
            except (ValueError,TypeError):
                参数=None
        if isinstance(参数,dict):
            for 键 in 关键键:
                if 键 in 参数 and isinstance(参数[键],str) and 参数[键]!='':
                    return 参数[键]
            片段=[]
            for 键,值 in 参数.items():
                if isinstance(值,(str,int,float,bool)):
                    片段.append(f'{键}={值}')
                if len(片段)>=2:
                    break
            return ' '.join(片段)
        if 原始参数 is None or 原始参数=='':
            return ''
        return str(原始参数)

    @staticmethod
    def 名样式(名字:str)->tuple:
        '工具名按类别上色：读品红、写黄、执行蓝、网络青，其余默认'
        if 名字 in 写类工具:
            return ('警告',)
        if 名字 in 读类工具:
            return ('行内',)
        if 名字 in 执行工具:
            return ('强调',)
        if 名字.startswith(网络工具前缀):
            return ('代码',)
        return ()

class 正文排版工具:
    '极简 Markdown 到带样式行，以及工具结果的折叠'
    @staticmethod
    def 渲染(文本:object,宽:int,基础:tuple=())->list:
        '按极简 Markdown 排成带样式的行，基础色用调用方给的'
        行表,_围栏=正文排版工具.排段落(文本,宽,基础,False)
        return 行表

    @staticmethod
    def 折叠(文本:object,宽:int)->list:
        '结果全文过长时只留头尾，中间一行说明省略多少行。差异片段给加减上色'
        行们=str(文本).split('\n')
        if len(行们)>全文上限行:
            行们=行们[:全文上限行]+[f'… 超过 {全文上限行} 行，余下不显示']
        是差异=any(行.startswith(('+++','---','@@')) for 行 in 行们)
        缩进=间距.缩进*' '

        def 一行(行:str)->list:
            '带缩进与差异色的一行'
            if 行=='':
                return 正文排版工具.片段行('')
            return 正文排版工具.片段行(缩进+行,正文排版工具.结果行样式(行,是差异))

        if len(行们)<=预览头行+预览尾行+1:
            return [一行(行) for 行 in 行们]
        结果=[一行(行) for 行 in 行们[:预览头行]]
        省略=len(行们)-预览头行-预览尾行
        结果.append(正文排版工具.片段行(f'{缩进}… {省略} 行已省略',('次要',)))
        for 行 in 行们[len(行们)-预览尾行:]:
            结果.append(一行(行))
        return 结果

    @staticmethod
    def 片段行(文本:str,样式:tuple=())->list:
        '一行的片断形式'
        return [(文本,样式)]

    @staticmethod
    def 行内片段(文本:str,基础:tuple=())->list:
        '''把一行拆成带样式的片断。
        认行内代码 `x`、粗体 **x** 与链接 [文本](地址)；链接地址括在灰色括号里。'''
        片段=[]
        缓冲=''
        序号=0
        长度=len(文本)
        while 序号<长度:
            字符=文本[序号]
            # 成对反引号收成行内代码
            if 字符=='`':
                结束=文本.find('`',序号+1)
                if 结束>序号+1:
                    if 缓冲!='':
                        片段.append((缓冲,基础))
                        缓冲=''
                    片段.append((文本[序号+1:结束],('行内',)))
                    序号=结束+1
                    continue
            # 成对双星号收成粗体
            if 文本.startswith('**',序号):
                结束=文本.find('**',序号+2)
                if 结束>序号+2:
                    if 缓冲!='':
                        片段.append((缓冲,基础))
                        缓冲=''
                    片段.append((文本[序号+2:结束],('粗体',)+tuple(基础)))
                    序号=结束+2
                    continue
            # 方括号链接拆成下划线文本，地址放进灰色括号
            if 字符=='[':
                中=文本.find('](',序号)
                if 中>序号:
                    尾=文本.find(')',中+2)
                    if 尾>中:
                        if 缓冲!='':
                            片段.append((缓冲,基础))
                            缓冲=''
                        片段.append((文本[序号+1:中],('下划线',)+tuple(基础)))
                        地址=文本[中+2:尾]
                        if 地址!='':
                            片段.append((' ('+地址+')',('次要',)))
                        序号=尾+1
                        continue
            # 不成标记的字符先攒下，扫完再交出去
            缓冲+=字符
            序号+=1
        if 缓冲!='':
            片段.append((缓冲,基础))
        return 片段

    @staticmethod
    def 折片段(片段列表:list,宽:int)->list:
        '按显示宽度折带样式的片断，交回 [[(文本,样式),...],...]'
        行表=[]
        当前=[]
        当前宽=0
        for 文本,样式 in 片段列表:
            for 段 in 宽度工具.折到宽度(文本,宽):
                段宽=宽度工具.字符串宽度(段)
                if 段=='':
                    continue
                if 当前宽+段宽>宽 and 当前宽>0:
                    行表.append(当前)
                    当前=[]
                    当前宽=0
                当前.append((段,样式))
                当前宽+=段宽
                if 当前宽>=宽:
                    行表.append(当前)
                    当前=[]
                    当前宽=0
        if len(当前)>0 or len(行表)==0:
            行表.append(当前)
        return 行表

    @staticmethod
    def 排段落(文本:object,宽:int,基础:tuple,围栏中:bool)->tuple:
        '把一段正文逐行排成片断行，交回 (行表, 末尾是否仍在代码围栏内)'
        结果=[]
        代码=围栏中
        for 原行 in str(文本).split('\n'):
            行=原行.rstrip()
            # 三反引号翻转围栏，进入时带上语言
            if 行.lstrip().startswith('```'):
                代码=not 代码
                if 代码:
                    语言=行.strip()[3:].strip()
                    结果.append([('  ```',('行内',)),(语言,('次要',))])
                continue
            # 围栏内只截宽，不再认标记
            if 代码:
                结果.append(正文排版工具.片段行('  '+宽度工具.切到宽度(行,max(1,宽-2))[0],基础)
                    if 行!='' else 正文排版工具.片段行(''))
                continue
            # 空行留白
            if 行.strip()=='':
                结果.append(正文排版工具.片段行(''))
                continue
            # 井号行去掉标记后按粗体折
            if 行.lstrip().startswith('#'):
                标题=行.lstrip().lstrip('#').strip()
                结果.extend(正文排版工具.折片段(
                    正文排版工具.行内片段(标题,('粗体',)+tuple(基础)),宽))
                continue
            # 列表去掉原符号，改成圆点
            if 行.lstrip().startswith(('- ','* ','+ ')):
                体=行.lstrip()[2:]
                片段=[('  · ',('行内',))]+正文排版工具.行内片段(体,基础)
                结果.extend(正文排版工具.折片段(片段,max(1,宽)))
                continue
            # 引用去掉大于号，改成竖线
            if 行.lstrip().startswith('> '):
                体=行.lstrip()[2:]
                片段=[('  │ ',('次要',))]+正文排版工具.行内片段(体,('次要',))
                结果.extend(正文排版工具.折片段(片段,max(1,宽)))
                continue
            # 普通行按行内标记折行
            结果.extend(正文排版工具.折片段(正文排版工具.行内片段(行,基础),宽))
        return [行 if len(行)>0 else 正文排版工具.片段行('') for 行 in 结果],代码

    @staticmethod
    def 结果行样式(行:str,是差异:bool)->tuple:
        '差异片段里才给加减上色，普通输出里的 + 与 - 不上色'
        if not 是差异:
            return ()
        if 行.startswith('+++') or 行.startswith('---'):
            return ('粗体',)
        if 行.startswith('+'):
            return ('成功',)
        if 行.startswith('-'):
            return ('错误',)
        if 行.startswith('@@'):
            return ('代码',)
        return ()

class 块:
    '块基类：持有键、种类、修订与按宽渲染的缓存'
    def __init__(自身,键:object,种类:str):
        '记下身份'
        自身.键=键
        自身.种类=种类
        自身.修订=0
        自身._缓存=None

    def 变(自身):
        '内容变了，高度与视口据此重算'
        自身.修订+=1

    def 渲染(自身,宽:int,密度:object)->list:
        '带缓存渲染，宽度、密度、修订任一变化就重算'
        缓存=自身._缓存
        if 缓存 is not None and 缓存[0]==宽 and 缓存[1]==密度 and 缓存[2]==自身.修订:
            return 缓存[3]
        行=自身.生成(宽,密度)
        自身._缓存=(宽,密度,自身.修订,行)
        return 行

    def 生成(自身,宽:int,密度:object)->list:
        '子类实现；基类不可渲染'
        raise NotImplementedError('块.生成')

class 用户块(块):
    '人说的话'
    def __init__(自身,键:object,文本:str):
        '记下正文'
        super().__init__(键,'用户')
        自身.文本=文本

    def 生成(自身,宽:int,密度:object)->list:
        '蓝色标签；正文整体蓝色，行内元素保留自己的色，末尾画分隔线'
        行=[正文排版工具.片段行('你',('粗体','用户'))]
        for 段 in 正文排版工具.渲染(自身.文本,宽-间距.缩进,('用户',)):
            行.append(([(间距.缩进*' ',())]+段)
                if len(段)>0 and 段[0][0]!='' else 正文排版工具.片段行(''))
        行.append(正文排版工具.片段行('─'*宽,('分隔',)))
        return 行

class 助手块(块):
    '助手的一条消息，可带推理与流式尾标'
    def __init__(自身,键:object):
        '初始为空'
        super().__init__(键,'助手')
        自身.文本=''
        自身.推理=''
        自身.正在流=False
        自身.显示标签=True
        自身._排头=None
        自身._推理排头=None

    def 追加(自身,文本:str):
        '流式追加正文'
        自身.文本=自身.文本+文本
        自身.正在流=True
        自身.变()

    def 追加推理(自身,文本:str):
        '流式累加推理文本'
        自身.推理=自身.推理+文本
        自身.变()

    def 落定(自身,文本:str):
        '流结束时用全文对一次，避免重复'
        自身.正在流=False
        if 文本!='':
            自身.文本=文本
        自身.变()

    def _排正文(自身,宽:int)->list:
        '流式排版时只重排最后一个换行之后的一段。整篇重排会随回复长度平方增长，已完成的行留在缓存里。'
        头=自身._排头
        if 头 is not None and 头[0]==宽 and 自身.文本.startswith(头[1]):
            前缀=头[1]
            行列表=头[2]
            围栏=头[3]
        else:
            前缀=''
            行列表=[]
            围栏=False
        切点=自身.文本.rfind('\n')
        if 切点>=len(前缀):
            新行,围栏=正文排版工具.排段落(自身.文本[len(前缀):切点],宽,('代码',),围栏)
            行列表.extend(新行)
            前缀=自身.文本[:切点+1]
        末行,_=正文排版工具.排段落(自身.文本[len(前缀):],宽,('代码',),围栏)
        自身._排头=(宽,前缀,行列表,围栏)
        return 行列表+末行

    def _排推理(自身,宽:int)->list:
        '推理是纯文本，按整行增量折行；流式时不再每帧重折整段。折到宽度不接受换行，所以先按行拆'
        头=自身._推理排头
        if 头 is not None and 头[0]==宽 and 自身.推理.startswith(头[1]):
            前缀=头[1]
            行列表=头[2]
        else:
            前缀=''
            行列表=[]
        切点=自身.推理.rfind('\n')
        if 切点>=len(前缀):
            for 逻辑行 in 自身.推理[len(前缀):切点].split('\n'):
                行列表.extend(宽度工具.折到宽度(逻辑行,宽))
            前缀=自身.推理[:切点+1]
        末行=宽度工具.折到宽度(自身.推理[len(前缀):],宽)
        自身._推理排头=(宽,前缀,行列表)
        return 行列表+末行

    def 生成(自身,宽:int,密度:object)->list:
        '绿色标签只在回合内首次出现；推理排在正文之上，正文整体青色，行内元素保留自己的色'
        行=[]
        if 自身.显示标签:
            行.append(正文排版工具.片段行('助手',('粗体','助手')))
        有推理=自身.推理.strip()!=''
        有正文=自身.文本.strip()!=''
        # 推理在正文之前：模型先想后答，回灌的消息体里也是这个顺序
        if 有推理:
            if 密度.显示推理:
                行.append([('  '+字形.展开+' 推理',('行内',))])
                for 段 in 自身._排推理(宽-间距.缩进*2):
                    行.append(正文排版工具.片段行('    '+段,('次要',)))
            else:
                推理行数=自身.推理.count('\n')+1
                行.append(正文排版工具.片段行(
                    f'  {字形.进行} 推理 {推理行数} 行',('次要',)))
        if 有正文:
            for 段 in 自身._排正文(宽-间距.缩进):
                行.append(([(间距.缩进*' ',())]+段)
                    if len(段)>0 and 段[0][0]!='' else 正文排版工具.片段行(''))
        elif not 有推理:
            行.append(正文排版工具.片段行('  （空回复）',('次要',)))
        if 自身.正在流:
            行[-1]=行[-1]+[(字形.流尾,('行内',))]
        return 行

class 工具块(块):
    '一次工具调用。折叠时只占一两行，展开才看全文'
    def __init__(自身,键:object,调用号:object,名字:str,摘要:str,参数:object):
        '记下调用身份与参数摘要'
        super().__init__(键,'工具')
        自身.调用号=调用号
        自身.名字=名字
        自身.摘要=摘要
        自身.参数=参数
        自身.结果=''
        自身.失败=False
        自身.结束=False
        自身.展开=False
        自身.耗时=None
        自身.组首=False
        自身.组内数=1
        自身.组内失败=0
        自身.开始时刻=time.monotonic()

    def 收结果(自身,文本:str,失败:bool):
        '接入工具结果，失败的一律先展开'
        自身.结果=文本
        自身.失败=失败
        自身.结束=True
        自身.耗时=max(0.0,time.monotonic()-自身.开始时刻)
        if 失败:
            自身.展开=True
        自身.变()

    def 切换展开(自身):
        '翻转折叠状态'
        自身.展开=not 自身.展开
        自身.变()

    def _首行(自身,宽:int)->list:
        '状态字形、展开切换、按类别上色的名字、灰色参数，耗时右对齐'
        if 自身.失败:
            标记,标记样式=字形.失败,('错误',)
        elif 自身.结束:
            标记,标记样式=字形.成功,('成功',)
        else:
            标记,标记样式=字形.进行,('强调',)
        可切换=自身.结束 and 自身.结果.strip()!=''
        切换=(字形.展开 if 自身.展开 else 字形.折叠) if 可切换 else ' '
        名字样式=('粗体',)+工具参数工具.名样式(自身.名字)
        耗时='' if 自身.耗时 is None else f'{自身.耗时:.1f}s'
        左=[(标记,标记样式),(' ',()),(切换,('代码',) if 可切换 else ()),
            (' ',()),(自身.名字,名字样式)]
        左宽=(宽度工具.字符串宽度(标记)+1+宽度工具.字符串宽度(切换)+1
            +宽度工具.字符串宽度(自身.名字))
        剩余=宽-左宽-宽度工具.字符串宽度(耗时)-2
        if 自身.摘要!='' and 剩余>3:
            裁剪=宽度工具.切到宽度(自身.摘要,剩余)[0]
            左=左+[('  ',()),(裁剪,('次要',))]
            左宽+=2+宽度工具.字符串宽度(裁剪)
        if 耗时!='':
            补=宽-左宽-宽度工具.字符串宽度(耗时)
            if 补>0:
                左=左+[(' '*补,()),(耗时,('次要',))]
        return 左

    def 生成(自身,宽:int,密度:object)->list:
        '组头、调用行、结果预览或全文'
        行=[]
        if 自身.组首 and 自身.组内数>1:
            组=[(f'{字形.工具组} {自身.组内数} 次调用',('强调',))]
            if 自身.组内失败>0:
                组.append((f' · {自身.组内失败} 失败',('错误',)))
            行.append(组)
        行.append(自身._首行(宽))
        if not 自身.结束 or 自身.结果.strip()=='':
            return 行
        if 自身.展开:
            行.extend(正文排版工具.折叠(自身.结果,宽))
        else:
            首行=自身.结果.split('\n')[0]
            行.append([('  '+宽度工具.切到宽度(首行,max(1,宽-2))[0],('次要',))])
        return 行

class 待办块(块):
    '最新一份待办整表'
    def __init__(自身,键:object,项列表:list):
        '记下条目'
        super().__init__(键,'待办')
        自身.项列表=项列表
        自身.展开=False

    def 生成(自身,宽:int,密度:object)->list:
        '折叠时一行计数，展开时逐项'
        完成=len([项 for 项 in 自身.项列表 if 项.get('status')=='completed'])
        进行=len([项 for 项 in 自身.项列表 if 项.get('status')=='in_progress'])
        待=len(自身.项列表)-完成-进行
        行=[[(字形.待办+' 待办 ',('粗体',)),
            (f'{完成} 完成 · {进行} 进行 · {待} 未开始',('次要',))]]
        if not 自身.展开:
            return 行
        for 项 in 自身.项列表:
            状态=项.get('status')
            勾=字形.勾选 if 状态=='completed' else 字形.未勾
            if 状态=='in_progress':
                样式=('强调',)
            elif 状态=='completed':
                样式=('成功',)
            else:
                样式=('次要',)
            行.append([('  '+勾+' ',样式),(str(项.get('content') or ''),())])
        return 行

class 通知块(块):
    '系统通知'
    def __init__(自身,键:object,文本:str,级别:str='信息'):
        '记下文本与级别'
        super().__init__(键,'通知')
        自身.文本=文本
        自身.级别=级别

    def 生成(自身,宽:int,密度:object)->list:
        '按级别着色，正文折行'
        样式={'信息':('次要',),'成功':('成功',),'警告':('警告',),'错误':('错误',)}
        行=[]
        for 段 in 宽度工具.折到宽度(自身.文本,max(1,宽-2)):
            行.append(正文排版工具.片段行('  '+段,样式.get(自身.级别,('次要',))))
        return 行

class 转场块(块):
    '回合结束这类分隔行'
    def __init__(自身,键:object,文本:str,级别:str='信息'):
        '记下文本与级别'
        super().__init__(键,'转场')
        自身.文本=文本
        自身.级别=级别

    def 生成(自身,宽:int,密度:object)->list:
        '前面空一行，再写一行；超宽时折行，错误消息里的定位才不会在行尾被截掉'
        样式={'成功':('成功',),'警告':('警告',),'错误':('错误',),'信息':('次要',)}
        行样式=样式.get(自身.级别,('次要',))
        行=[正文排版工具.片段行('')]
        for 段 in 宽度工具.折到宽度(自身.文本,max(1,宽-2)):
            行.append(正文排版工具.片段行(段,行样式))
        return 行
