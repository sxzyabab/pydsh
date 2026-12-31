'''图标与画稿：代码文件类型分类、文件类型字形、权限图标、引用图标与插件画稿'''
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from itertools import count as 计数
lazy from pywebbridge.元素 import div
lazy from ..icons.图标库 import (
    clipPath,
    defs,
    foreignObject,
    g,
    linearGradient,
    path,
    rect,
    stop,
    svg,
    图标,
    常规描边,
    中等描边,
    描边画稿集,
)
if 仅类型检查:
    from pywebbridge.元素 import 元素

__all__=[#仅中文公开名
    #材料图标
    '材料图标',
    #代码文件类型
    '代码文件类型表','文件类型分类',
    #文件类型
    '文件类型字形','传统文件类型表',
    #权限图标
    '权限画稿',
    #插件画稿
    '插件画稿终端','插件画稿循环','插件画稿子智能体','插件画稿搜索','插件画稿默认',
]

#Material 字形名到本仓图标表名字的对照。上游用的是 SVG 图标集，
#这里没有图标字体可依赖，所以按同义字形落到图标表里已有的一枚；
#对照表与图标表都没有的名字由 图标 抛 基础界面错误，不留空
字形对照=frozendict({
    'warning':'warning-16',
    'edit':'edit-16',
    'delete':'trash-16',
    'call_split':'branch-16',
    'content_copy':'copy-16',
    'archive':'archive-16',
    'unarchive':'unarchive-16',
    'push_pin':'pin-fill-16',
    'keep':'pin-outline-16',
    'draft':'list-pen-16',
    'table_chart':'data-16',
    'folder':'folder-close-16',
    'html':'code-16',
    'image':'browse-16',
    'markdown':'list-pen-16',
    'pdf':'browse-16',
    'picture_as_pdf':'browse-16',
    'slideshow':'play-16',
    'movie':'play-16',
    'description':'list-pen-16',
    'notes':'list-pen-16',
    'code':'code-16',
})


class 材料图标(svg):
    'Material 字形名的一枚图标。名字先经 字形对照 落到图标表；未知名字抛 基础界面错误，不画空框'
    def __init__(自身,字形名:str,尺寸:int|None=None,附加类:str|None=None,样式模块:str|None=None):
        '字形名先转字符串；尺寸与附加类只在调用方给出时才写进属性'
        名=str(字形名)
        段=名.rsplit('-',1)
        if len(段)==2 and 段[1].isdigit():
            名=段[0]
        表名=字形对照.get(名,名)
        属性={}
        if 尺寸 is not None:
            属性['size']=尺寸
        图=图标(表名,属性)
        图属性=dict(图.属性)
        图属性['aria-hidden']='true'
        #类名带上 材料图标，调用方样式表里按这个名字写的对齐与颜色才命得中
        图属性['class']='材料图标' if 附加类 is None else '材料图标 '+附加类
        if 样式模块 is not None:
            图属性['data-dsh-css']=样式模块
        super().__init__(图属性,*图.子节点)

代码文件类型表=(#代码文件类型元组
    'angular','c','clojure','cmake','cpp','csharp','css','dart','docker','elixir',
    'env','erlang','flutter','git','go','graphql','haskell','ini','java','javascript',
    'json','kotlin','lua','makefile','node','objective-c','perl','php','powershell',
    'protobuf','python','r','react','ruby','rust','scala','shell','solidity','sql',
    'svelte','swift','toml','typescript','vue','wasm','xml','yaml','zig',
)#类型表结束

_代码文件类型集=frozenset(代码文件类型表)#类型集合

_文件名类型={#整名 → 类型
    '.bash_profile':'shell','.bashrc':'shell','.env':'env',
    '.gitattributes':'git','.gitconfig':'git','.gitignore':'git','.gitmodules':'git',
    '.mailmap':'git','.profile':'shell','.zprofile':'shell','.zshrc':'shell',
    'bsdmakefile':'makefile','cmakelists.txt':'cmake','commit_editmsg':'git',
    'compose.yaml':'docker','compose.yml':'docker',
    'docker-compose.yaml':'docker','docker-compose.yml':'docker','dockerfile':'docker',
    'gemfile':'ruby','gnumakefile':'makefile','guardfile':'ruby','makefile':'makefile',
    'npm-shrinkwrap.json':'node','package-lock.json':'node','package.json':'node',
    'podfile':'ruby','rakefile':'ruby',
}#整名结束

_文件名前缀类型=(#前缀 → 类型
    ('dockerfile.','docker'),
    ('.env.','env'),
)#前缀结束

_文件名后缀类型=(#后缀 → 类型
    ('.component.ts','angular'),('.component.html','angular'),('.directive.ts','angular'),
    ('.service.ts','angular'),('.module.ts','angular'),('.pipe.ts','angular'),
    ('.guard.ts','angular'),('.interceptor.ts','angular'),('.dockerfile','docker'),
)#后缀结束

_代码扩展名={#扩展名 → 类型
    'bash':'shell','c':'c','c++':'cpp','cc':'cpp','cfg':'ini','cjs':'javascript',
    'clj':'clojure','cljc':'clojure','cljs':'clojure','cmake':'cmake','cpp':'cpp',
    'cs':'csharp','csh':'shell','css':'css','csx':'csharp','cts':'typescript','cxx':'cpp',
    'dart':'dart','dtd':'xml','edn':'clojure','env':'env','erl':'erlang','es6':'javascript',
    'escript':'erlang','ex':'elixir','exs':'elixir','fish':'shell','gemspec':'ruby',
    'go':'go','gql':'graphql','graphql':'graphql','h':'c','h++':'cpp','hh':'cpp',
    'hpp':'cpp','hrl':'erlang','hs':'haskell','hxx':'cpp','ini':'ini','ipp':'cpp',
    'java':'java','js':'javascript','json':'json','json5':'json','jsonc':'json',
    'jsx':'react','ksh':'shell','kt':'kotlin','kts':'kotlin','lhs':'haskell','lua':'lua',
    'm':'objective-c','mak':'makefile','mjs':'javascript','mk':'makefile','mm':'objective-c',
    'mts':'typescript','node':'node','pch':'objective-c','php':'php','php3':'php',
    'php4':'php','php5':'php','phps':'php','phtml':'php','pl':'perl','plist':'xml',
    'pm':'perl','pod':'perl','proto':'protobuf','ps1':'powershell','psd1':'powershell',
    'psm1':'powershell','py':'python','pyi':'python','pyw':'python','pyx':'python',
    'r':'r','rake':'ruby','rb':'ruby','rmd':'r','rs':'rust','sc':'scala','scala':'scala',
    'sh':'shell','sol':'solidity','sql':'sql','svelte':'svelte','swift':'swift','t':'perl',
    'tcsh':'shell','toml':'toml','tpp':'cpp','ts':'typescript','tsx':'react','vue':'vue',
    'wasm':'wasm','wast':'wasm','wat':'wasm','xml':'xml','xsd':'xml','xsl':'xml',
    'xslt':'xml','yaml':'yaml','yml':'yaml','zig':'zig','zsh':'shell',
}#扩展名结束

_链接代码扩展名=frozenset({#链接代码扩展名
    'ts','tsx','js','jsx','mjs','cjs','cts','mts','css','scss','sass','less','html','htm',
    'vue','svelte','astro','json','jsonc','json5','yaml','yml','toml','xml','ini','env',
    'sh','bash','zsh','fish','ps1','bat','cmd','py','pyi','rb','rs','go','java','kt','kts',
    'c','cc','cpp','cxx','h','hh','hpp','cs','php','swift','sql','csv','tsv','proto',
    'graphql','gql','lua','r','pl','scala','clj','cljs','ex','exs','erl','hs','dart',
})#链接扩展结束

传统文件类型表=('code','excel','folder','html','image','markdown','other','pdf','ppt','video','word')#传统类别

_呈现扩展名表={#扩展名 → 分类（代码扩展由代码分类器先接管）
    'scss':'code','sass':'code','less':'code','vue':'code','svelte':'code','astro':'code',
    'bat':'code','cmd':'code','csv':'code','tsv':'code',
    'html':'html','htm':'html',
    'png':'image','jpg':'image','jpeg':'image','gif':'image','svg':'image','webp':'image',
    'avif':'image','bmp':'image','ico':'image','tif':'image','tiff':'image','heic':'image','heif':'image',
    'md':'markdown','mdx':'markdown','markdown':'markdown',
    'pdf':'pdf','ppt':'ppt','pptx':'ppt','key':'ppt',
    'mp4':'video','mov':'video','m4v':'video','webm':'video','mkv':'video','avi':'video','mpg':'video','mpeg':'video',
    'doc':'word','docx':'word','rtf':'word','odt':'word','pages':'word',
    'xls':'excel','xlsx':'excel','xlsm':'excel','numbers':'excel',
}#扩展结束

_整名类型={#整名 → 分类
    'changelog':'markdown','contributing':'markdown','readme':'markdown',
}#整名结束

字形表=frozendict({
    'code':'code','excel':'table_chart','folder':'folder','html':'html',
    'image':'image','markdown':'notes','pdf':'picture_as_pdf','ppt':'slideshow',
    'video':'movie','word':'description','other':'draft',
})#类型 → Material 字形名


class 文件类型分类:
    '路径与扩展名到代码类型、呈现类别的分类'
    @staticmethod
    def 路径末段(路径:str)->str:
        '正斜杠或反斜杠分隔的末段'
        return 路径[max(路径.rfind('/'),路径.rfind('\\'))+1:]

    @staticmethod
    def 是否代码文件类型(类型:str)->bool:
        '判定已解析文件类型是否使用全彩代码图标集'
        return 类型 in _代码文件类型集

    @staticmethod
    def 是否链接代码扩展名(扩展名:str)->bool:
        '判定扩展名是否属于既有粗粒度链接代码类别'
        return 扩展名.lower() in _链接代码扩展名

    @classmethod
    def 分类代码文件类型(类,名:str,扩展名:str,上下文:dict|None=None)->str|None:
        '按映射优先级解析最具体的代码/配置图标；传统分类器接管时返回 None'
        if 名 in _文件名类型:
            return _文件名类型[名]
        for 前缀,类型 in _文件名前缀类型:
            if 名.startswith(前缀):
                return 类型
        for 后缀,类型 in _文件名后缀类型:
            if 名.endswith(后缀):
                return 类型
        #dart 要在上下文的 pubspec.yaml 里看到 flutter: 才算 flutter
        if 扩展名=='dart' and 上下文 is not None:
            文件表=上下文['files'] if 'files' in 上下文 else {}
            规范=None
            for 路径,文本 in 文件表.items():
                if 类.路径末段(路径).lower()=='pubspec.yaml':
                    规范=文本
                    break
            if 规范 is not None and 'flutter:' in 规范:
                return 'flutter'
        if 扩展名 in _代码扩展名:
            return _代码扩展名[扩展名]
        return None

    @classmethod
    def 文件扩展名(类,路径:str)->str:
        '对齐 fileExtension：末段最后一点之后；无或尾点则空串'
        名=类.路径末段(路径)
        点=名.rfind('.')
        return '' if 点<0 else 名[点+1:]

    @classmethod
    def 分类文件类型(类,路径:str,上下文:dict|None=None)->str:
        '对齐 classifyFileType：代码规则优先，未知回落 other。不含 folder'
        名=类.路径末段(路径).lower()
        扩展=类.文件扩展名(名).lower()
        代码=类.分类代码文件类型(名,扩展,上下文)
        if 代码 is not None:
            return 代码
        if 名 in _整名类型:
            return _整名类型[名]
        if 扩展 in _呈现扩展名表:
            return _呈现扩展名表[扩展]
        return 'other'


class 文件类型字形(svg):
    '文件类型图标。类型先落到 Material 字形名，画出的是 svg 本身；名字不在表里抛 基础界面错误'
    def __init__(自身,类别:str|None=None,路径:str='',上下文:dict|None=None,尺寸:int=28,附加类:str|None=None,样式模块:str|None=None):
        '类别由路径推出或直接给出。附加类与样式模块并进根属性'
        if 类别 is None:
            类型=文件类型分类.分类文件类型(路径,上下文)
        else:
            类型=类别
        属性={'size':尺寸}
        表名=字形对照.get(字形表[类型],字形表[类型])
        图=图标(表名,属性)
        图属性=dict(图.属性)
        图属性['aria-hidden']='true'
        if 附加类 is not None:
            图属性['class']='图标 '+附加类
        if 样式模块 is not None:
            图属性['data-dsh-css']=样式模块
        super().__init__(图属性,*图.子节点)


class 权限画稿:
    '权限图标的四份盾牌画稿，以及按种类分派的引用画稿'
    @staticmethod
    def 只读(属性:object=None,描边宽:int|float=常规描边)->元素:
        '盾牌加勾'
        return 描边图标工具.画描边(属性,'0 0 16 16',[
            'M5.08545 8.13775L7.18455 10.2368C7.26636 10.3187 7.4003 10.3142 7.47649 10.2271L11.5148 5.61194',
            {'d':'M6.59624 2.14853C7.50155 1.80917 8.49914 1.80919 9.40444 2.14859L13.9245 3.84317V7.11961C13.9245 11.6089 10.5565 13.5975 8.00035 14.5779C5.44423 13.5975 2.07544 11.6089 2.07544 7.11961V3.84317L6.59624 2.14853Z','stroke':'currentColor','strokeLinejoin':'round'},
        ],16,描边宽)

    @staticmethod
    def 只读中等(属性:object=None)->元素:
        '只读权限，1.3 描边'
        return 权限画稿.只读(属性,中等描边)

    @staticmethod
    def 工作区写(属性:object=None,描边宽:int|float=常规描边)->元素:
        '盾牌、横线和角上的笔'
        return 描边图标工具.画描边(属性,'0 0 16 16',[
            {'d':'M6.4209 1.68067C7.43922 1.299 8.56177 1.29898 9.58008 1.68067L14.0996 3.375C14.2946 3.44811 14.4236 3.63455 14.4238 3.84278V6.89063C14.1115 6.71853 13.7761 6.58312 13.4238 6.48926V4.18946L9.22852 2.61621C8.43657 2.31947 7.56341 2.31939 6.77148 2.61621L2.5752 4.18946V7.11914C2.5752 11.1796 5.52369 13.056 8 14.0391C8.27653 13.9293 8.55827 13.8067 8.8418 13.6729C9.07101 13.9468 9.33228 14.1929 9.62012 14.4053C9.12409 14.6579 8.63578 14.8696 8.17871 15.0449C8.0637 15.0889 7.93628 15.0889 7.82129 15.0449C5.22011 14.0472 1.5752 11.9381 1.5752 7.11914V3.84278C1.57541 3.63469 1.70463 3.44821 1.89941 3.375L6.4209 1.68067Z','fill':'currentColor'},
            'M5.26392 6.60339H10.7361',
            'M5.26392 9.86902H8.32833',
            {'d':'M10.0317 13.2229C10.263 13.3929 10.4943 13.563 10.7256 13.733C10.7932 13.6482 10.8608 13.5634 10.9284 13.4786C12.1455 11.9522 13.3626 10.4258 14.5798 8.89935C14.6474 8.81455 14.715 8.72975 14.7826 8.64495C14.4143 8.37419 14.046 8.10344 13.6777 7.83268C13.6169 7.92252 13.5562 8.01236 13.4954 8.10219C12.4016 9.71926 11.3078 11.3363 10.214 12.9534C10.1532 13.0432 10.0924 13.1331 10.0317 13.2229Z','fill':'currentColor'},
            {'d':'M12.6516 12.6696C12.6516 12.925 12.6516 13.1804 12.6516 13.4359C12.6952 13.4378 12.7387 13.4398 12.7823 13.4417C13.5663 13.4768 14.3504 13.5118 15.1345 13.5469C15.178 13.5488 15.2216 13.5508 15.2651 13.5527C15.2651 13.2194 15.2651 12.8861 15.2651 12.5527C15.2216 12.5547 15.178 12.5566 15.1345 12.5586C14.3504 12.5936 13.5663 12.6287 12.7823 12.6637C12.7387 12.6657 12.6952 12.6676 12.6516 12.6696Z','fill':'currentColor'},
        ],16,描边宽)

    @staticmethod
    def 工作区写中等(属性:object=None)->元素:
        '工作区可写，1.3 描边'
        return 权限画稿.工作区写(属性,中等描边)

    @staticmethod
    def 完全访问(属性:object=None,描边宽:int|float=常规描边)->元素:
        '盾牌加感叹号'
        return 描边图标工具.画描边(属性,'0 0 16 16',[
            {'d':'M6.59624 2.14853C7.50155 1.80917 8.49914 1.80919 9.40444 2.14859L13.9245 3.84317V7.11961C13.9245 11.6089 10.5565 13.5975 8.00035 14.5779C5.44423 13.5975 2.07544 11.6089 2.07544 7.11961V3.84317L6.59624 2.14853Z','stroke':'currentColor','strokeLinejoin':'round'},
            'M8 4.39209V9.89209',
            'M8 10.8081V11.8081',
        ],16,描边宽)

    @staticmethod
    def 完全访问中等(属性:object=None)->元素:
        '完全访问，1.3 描边'
        return 权限画稿.完全访问(属性,中等描边)

    @staticmethod
    def 自动审阅(属性:object=None,描边宽:int|float=常规描边)->元素:
        '盾牌加字母'
        return 描边图标工具.画描边(属性,'0 0 16 16',[
            {'d':'M6.59624 2.14853C7.50155 1.80917 8.49914 1.80919 9.40444 2.14859L13.9245 3.84317V7.11961C13.9245 11.6089 10.5565 13.5975 8.00035 14.5779C5.44423 13.5975 2.07544 11.6089 2.07544 7.11961V3.84317L6.59624 2.14853Z','stroke':'currentColor','strokeLinejoin':'round'},
            {'d':'M5.75 10.15L8 4.95L10.25 10.15M6.43 8.59H9.57','stroke':'currentColor','strokeLinecap':'round','strokeLinejoin':'round'},
        ],16,描边宽)

    @staticmethod
    def 自动审阅中等(属性:object=None)->元素:
        '自动审阅，1.3 描边'
        return 权限画稿.自动审阅(属性,中等描边)

    @staticmethod
    def 引用(属性:object=None,描边宽:int|float=常规描边)->元素:
        'session 用聊天线，file 用浏览，folder 用合上的文件夹'
        合成=属性 if isinstance(属性,dict) else {}
        种类=合成.get('kind')
        if 种类=='session':
            return 描边画稿集.聊天线(合成,描边宽)
        if 种类=='file':
            return 描边画稿集.浏览(合成,描边宽)
        if 种类=='folder':
            return 描边画稿集.关文件夹(合成,描边宽)
        raise ValueError('引用图标种类不可达：'+str(种类))

    @staticmethod
    def 引用中等(属性:object=None)->元素:
        '1.3 引用图标'
        return 权限画稿.引用(属性,中等描边)


_序号=计数(1)


class 插件画稿工具:
    '插件画稿的公共外壳与共用小件'
    @staticmethod
    def 取下一标识()->str:
        '每个实例一份 svg 定义 id，避免 url(#) 撞车'
        return 'dsh_plugin_art_'+str(next(_序号))

    @staticmethod
    def 计算图属性(边长像素:int|float,类名:str|None=None)->dict:
        '36 视口的装饰 svg 属性。类名为空时不写 class'
        属性={
            'width':str(边长像素),
            'height':str(边长像素),
            'viewBox':'0 0 36 36',
            'fill':'none',
            'xmlns':'http://www.w3.org/2000/svg',
        }
        if 类名 is not None:
            属性['class']=类名
        return 属性


class 画稿路径(path):
    '一条装饰路径。描边、填充与描边宽逐项可选'
    def __init__(自身,数据:str,描边:str|None=None,填充:str|None=None,描边宽:str|None=None):
        属性={'d':数据}
        if 描边 is not None:
            属性['stroke']=描边
        if 描边宽 is not None:
            属性['stroke-width']=描边宽
        if 填充 is not None:
            属性['fill']=填充
        super().__init__(属性)


class 插件画稿外壳(svg):
    '插件画稿的公共外壳：36 视口的静态 svg'

    def __init__(自身,边长像素:int=36,类名:str|None=None):
        '子类只负责画内容，画内容不得读 自身.属性'
        super().__init__(插件画稿工具.计算图属性(边长像素,类名),*自身.画内容())

    def 画内容(自身)->list:
        '返回这一份画稿的子节点列'
        raise NotImplementedError(type(自身).__name__+' 没有实现画内容')


class 插件画稿终端(插件画稿外壳):
    '浅蓝终端画稿。静态'

    def 画内容(自身)->list:
        return [
            画稿路径('M10 11L16.606 17.606C16.6841 17.6841 16.6841 17.8107 16.606 17.8888L10 24.4948','#679EFE',None,'3.5'),
            画稿路径('M20.1211 24.4946H26.8685','#679EFE',None,'3.5'),
        ]


class 插件画稿循环(插件画稿外壳):
    '四片叶子绕中心。静态'

    def 画内容(自身)->list:
        标识=插件画稿工具.取下一标识()
        定义=defs({},linearGradient({
            'id':标识+'a',
            'x1':'16.7911',
            'y1':'16.1655',
            'x2':'8.98192',
            'y2':'8.74289',
            'gradientUnits':'userSpaceOnUse',
        },stop({'stop-color':'#A23AE7'}),stop({'offset':'1','stop-color':'#E2E2E2'})))
        return [
            画稿路径('M18.0486 28.4901C12.0858 28.4901 7.25195 23.6562 7.25195 17.6934C13.2148 17.6934 18.0486 22.5272 18.0486 28.4901Z',None,'#A797FC'),
            画稿路径('M18.0486 6.89667C12.0858 6.89667 7.25195 11.7305 7.25195 17.6934C13.2148 17.6934 18.0486 12.8595 18.0486 6.89667Z',None,'url(#'+标识+'a)'),
            画稿路径('M18.0485 28.4901C24.0114 28.4901 28.8452 23.6562 28.8452 17.6934C22.8824 17.6934 18.0485 22.5272 18.0485 28.4901Z',None,'#4561EE'),
            画稿路径('M18.0485 6.89667C24.0114 6.89667 28.8452 11.7305 28.8452 17.6934C22.8824 17.6934 18.0485 12.8595 18.0485 6.89667Z',None,'#658EFF'),
            定义,
        ]


class 插件画稿子智能体(插件画稿外壳):
    '两块叠着的圆角方。静态'

    def 画内容(自身)->list:
        标识=插件画稿工具.取下一标识()
        #右下与左上各一块渐变矩形，渐变 id 跟这份实例
        右下矩形=rect({
            'x':'14.9893',
            'y':'15.1877',
            'width':'12.2365',
            'height':'12.2365',
            'rx':'2',
            'fill':'url(#'+标识+'a)',
            'fill-opacity':'0.8',
        })
        左上矩形=rect({
            'x':'8.87109',
            'y':'9.0697',
            'width':'12.2365',
            'height':'12.2365',
            'rx':'2',
            'fill':'url(#'+标识+'b)',
            'fill-opacity':'0.8',
        })

        def 渐变(名字:str,坐标:tuple,起色:str,终色:str)->元素:
            '一条纵向渐变'
            return linearGradient({
                'id':标识+名字,
                'x1':坐标[0],
                'y1':坐标[1],
                'x2':坐标[2],
                'y2':坐标[3],
                'gradientUnits':'userSpaceOnUse',
            },stop({'stop-color':起色}),stop({'offset':'1','stop-color':终色}))
        定义=defs({},*[
            渐变('a',('21.1075','15.1877','21.1075','27.4243'),'#45E7A4','#05909D'),
            渐变('b',('14.9894','9.0697','14.9894','21.3063'),'#69B9FF','#324DE2'),
        ])
        return [右下矩形,左上矩形,定义]


class 插件画稿搜索(插件画稿外壳):
    '锥形渐变环和手柄。环用 foreignObject 里的 conic-gradient。静态'

    def 画内容(自身)->list:
        标识=插件画稿工具.取下一标识()
        加柄=path({
            'd':'M26.5362 26.9865L22.3813 22.8317',
            'stroke':'#658EFF',
            'stroke-width':'3',
        })
        色块=div({},样式={'background':'conic-gradient(from 90deg, rgb(65, 225, 172) 0deg, rgb(101, 142, 255) 62.0619deg, rgb(65, 225, 172) 360deg)','height':'100%','width':'100%'})
        外来=foreignObject({
            'x':'-958.94',
            'y':'-958.94',
            'width':'1917.88',
            'height':'1917.88',
        },色块)
        内组=g({'transform':'matrix(0.0119394 -0.00173904 0.00173904 0.0119394 15.7661 16.2159)'},外来)
        裁组=g({'clip-path':'url(#'+标识+'ring)'},内组)
        定义=defs({},clipPath({'id':标识+'ring'},path({
            'd':'M21.9717 16.2159H19.9717C19.9717 18.5386 18.0888 20.4215 15.7661 20.4215V22.4215V24.4215C20.2979 24.4215 23.9717 20.7478 23.9717 16.2159H21.9717ZM15.7661 22.4215V20.4215C13.4434 20.4215 11.5605 18.5386 11.5605 16.2159H9.56055H7.56055C7.56055 20.7478 11.2343 24.4215 15.7661 24.4215V22.4215ZM9.56055 16.2159H11.5605C11.5605 13.8933 13.4434 12.0104 15.7661 12.0104V10.0104V8.01038C11.2343 8.01038 7.56055 11.6841 7.56055 16.2159H9.56055ZM15.7661 10.0104V12.0104C18.0888 12.0104 19.9717 13.8933 19.9717 16.2159H21.9717H23.9717C23.9717 11.6841 20.2979 8.01038 15.7661 8.01038V10.0104Z',
        })))
        return [加柄,裁组,定义]


class 插件画稿默认(插件画稿外壳):
    '没有专属画稿时的连接块。静态'

    def 画内容(自身)->list:
        标识=插件画稿工具.取下一标识()
        定义=defs({},linearGradient({
            'id':标识+'a',
            'x1':'15.1481',
            'y1':'9.94188',
            'x2':'15.1481',
            'y2':'13.6375',
            'gradientUnits':'userSpaceOnUse',
        },stop({'stop-color':'#54ECE7'}),stop({'offset':'1','stop-color':'#658EFF'})))
        return [
            画稿路径('M24.6294 8.63696C26.2862 8.63705 27.6294 9.98016 27.6294 11.637V12.7825C27.6292 14.4391 26.2861 15.7824 24.6294 15.7825H23.4839C22.6519 15.7825 21.5454 16.3459 21.5454 17.1778V18.1573C21.5454 18.7757 22.216 19.1966 22.8345 19.1965H24.6294C26.2861 19.1965 27.6292 20.5398 27.6294 22.1965V23.9924C27.6292 25.6491 26.2861 26.9924 24.6294 26.9924H22.8345C21.1778 26.9924 19.8347 25.649 19.8345 23.9924V22.1965C19.8345 21.7148 19.4957 21.2327 19.014 21.2327H16.4792C15.7975 21.2327 15.3374 22.0061 15.3374 22.6877V23.8333C15.3373 25.49 13.9942 26.8333 12.3374 26.8333H11.1919C9.53509 26.8333 8.19198 25.49 8.19189 23.8333V22.6877C8.19189 21.0309 9.53504 19.6877 11.1919 19.6877H12.3374C13.1964 19.6877 14.3999 19.0959 14.3999 18.2369V16.0185C14.3999 14.9518 15.2646 14.0872 16.3312 14.0872H19.435C20.0596 14.0872 20.484 13.4071 20.4839 12.7825V11.637C20.4839 9.98011 21.827 8.63696 23.4839 8.63696H24.6294ZM13.4116 11.2468C13.4116 12.6882 12.2431 13.8567 10.8018 13.8567C9.36037 13.8567 8.19189 12.6882 8.19189 11.2468C8.19189 9.80544 9.36037 8.63696 10.8018 8.63696C12.2431 8.63696 13.4116 9.80544 13.4116 11.2468Z',None,'url(#'+标识+'a)'),
            定义,
        ]

