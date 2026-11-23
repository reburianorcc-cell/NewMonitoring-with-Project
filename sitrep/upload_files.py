"""Track which original files supply each active SitRep section."""
import base64

from .auto_upload import prepare_batch


def source_map(files, summary):
    names=sorted(files,key=len,reverse=True)
    result={}
    for row in summary:
        label=row['File / worksheet']
        filename=next((name for name in names if label==name or label.startswith(name+' / ')),None)
        if filename:
            result.setdefault(row['Detected section'],[])
            if filename not in result[row['Detected section']]:
                result[row['Detected section']].append(filename)
    return result


def remove_file(book,meta,filename):
    sources=dict(meta.get('source_files',{}))
    if filename not in sources:
        raise ValueError('That upload was already removed.')
    del sources[filename]
    active=dict(meta.get('active_upload_sources',{}))
    book=dict(book)
    for section,names in list(active.items()):
        if filename not in names:
            continue
        remaining=[name for name in names if name in sources]
        if remaining:
            rebuilt,_,errors=prepare_batch([(name,base64.b64decode(sources[name])) for name in remaining])
            if errors or section not in rebuilt:
                raise ValueError('Could not rebuild '+section+' from the remaining uploads.')
            book[section]=rebuilt[section]
            active[section]=remaining
        else:
            active.pop(section)
            if section=='Main Spot':
                # Preserve the selected report identity; clear other imported spot fields.
                frame=book[section]
                saved=dict(meta.get('original_main_spot',{}))
                if not saved:
                    keys=['SpotName','Event:','Sitrep No.','Update date and time']
                    saved={key:frame.iloc[0][key] for key in keys if key in frame and not frame.empty}
                book[section]=frame.iloc[:0].copy()
                if saved:
                    book[section].loc[0]={c:saved.get(c) for c in frame.columns}
            else:
                from .workspaces import blank_book
                empty=blank_book().get(section)
                if empty is None:
                    book.pop(section,None)
                else:
                    book[section]=empty
    return book,{**meta,'source_files':sources,'active_upload_sources':active}
