'浏览器安全的 `@file` 词法，终端与 Web 客户端共享。活动令牌是光标左侧尚未结束的 @ 路径'
import re

__all__=['光标处活动令牌','格式化文件提及']

引号令牌=re.compile(r'(?:^|\s)(@"([^"]*))$',re.UNICODE)
普通令牌=re.compile(r'(?:^|\s)(@([^\s]*))$',re.UNICODE)

def 光标处活动令牌(文本行,光标列):
    '提取光标处的 @path 或 @"path" 令牌；邮箱里的 @ 不算'
    光标前=文本行[:光标列]
    引号匹配=引号令牌.search(光标前)
    if 引号匹配 is not None:
        return {'prefix':引号匹配.group(1),'query':引号匹配.group(2),'quoted':True}
    普通匹配=普通令牌.search(光标前)
    if 普通匹配 is None:
        return None
    return {'prefix':普通匹配.group(1),'query':普通匹配.group(2),'quoted':False}

def 格式化文件提及(候选,保留引号):
    '空白路径用 @"path"；目录保留未闭合引号以便继续补全'
    路径=候选['path']+('/' if 候选.get('kind')=='directory' else '')
    if re.search(r'[\x00-\x1f\x7f-\x9f"]',路径):
        return None
    需要引号=保留引号 or bool(re.search(r'\s',路径))
    if not 需要引号:
        return '@'+路径
    if 候选.get('kind')=='directory':
        return '@"'+路径
    return '@"'+路径+'"'
