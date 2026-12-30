"""Build the standalone RHMI app bundled with the Bluetooth agent."""
import io
import zipfile
from resources import LANGUAGES, ROOT

MODEL = b'''<?xml version="1.0" encoding="utf-8"?>
<pluginApps>
  <pluginApp applicationType="Custom" applicationWeight="191" entryButtonFocusID="32749" insertAfterFocusID="2270" insertStateID="20" text="NBT Core">
    <entryButton action="5" id="1" model="3" imageModel="4" previewModel="13"/>
    <actions><hmiAction id="5" target="10"/><raAction id="130"/></actions>
    <models>
      <textIdModel id="3" textId="56001"/><imageIdModel id="4" imageId="56001"/>
      <textIdModel id="6" textId="56002"/><raDataModel id="14"/>
      <raPreviewModel id="13" modelType="StatePreview" previewState="10"/>
    </models>
    <events><focusEvent id="50" target="14"/></events>
    <hmiStates><hmiState id="10" text="NBT Core" textModel="3"><components>
      <label id="12" model="14"/>
      <button id="72" model="6" action="130" text="Start Bluetooth agent"/>
    </components></hmiState></hmiStates>
  </pluginApp>
</pluginApps>'''


def archive(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as z:
        for name, raw in files.items():
            entry = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            z.writestr(entry, raw, compress_type=zipfile.ZIP_DEFLATED)
    return stream.getvalue()


def entry_header(module):
    texts = {lang+'.txt': ('100000='+label+'\n56001=NBT Core\n56002='+
             ('\u0417\u0430\u043f\u0443\u0441\u0442\u0438\u0442\u044c Bluetooth' if lang=='ru' else 'Start Bluetooth agent')+'\n').encode()
             for lang, label in LANGUAGES.items()}
    icon = (ROOT/'hmi/assets/ui/system.png').read_bytes()
    parts = dict(Blob=module, Model=MODEL, Texts=archive(texts), Images=archive({'56001.png':icon}))
    return ''.join('static const unsigned char agentEntry'+name+'[]={\n'+
                   '\n'.join(','.join(map(str, data[i:i+32]))+',' for i in range(0,len(data),32))+'\n};\n'
                   for name, data in parts.items())
