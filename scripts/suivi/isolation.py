from calculs import exiger
def visible(obj):
    return not isinstance(obj,dict) or (obj.get('public',True) is True and obj.get('prive',False) is False
            and obj.get('confidentiel',False) is False and obj.get('visibilite','client') in ('client','public'))

def verifier_mandat(obj,mission,domaine):
    """Ne jamais écraser la provenance d'une pièce en lui affectant la mission de l'édition."""
    if isinstance(obj,dict):
        for cle in ('mission','mandat','client_id','mission_id','dossier_id'):
            exiger(cle not in obj or obj[cle]==mission,'Identifiant de mission discordant')
        exiger('domaine' not in obj or obj['domaine']==domaine,'Domaine étranger au dossier')
        for v in obj.values():verifier_mandat(v,mission,domaine)
    elif isinstance(obj,(list,tuple)):
        for v in obj:verifier_mandat(v,mission,domaine)
