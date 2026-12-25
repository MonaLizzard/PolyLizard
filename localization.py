"""Per-member UI localization for PolyLizard.

Discord's interaction locale is preferred. English is the fallback for
unsupported or unavailable locales.
"""

import re

SUPPORTED_UI_LANGUAGES = {"en", "ru", "de", "fr", "it", "nl", "es", "pt"}


def get_user_language(interaction) -> str:
    locale = getattr(interaction, "locale", None)
    value = getattr(locale, "value", locale)
    if not value:
        return "en"
    language = re.split(r"[-_]", str(value).lower(), maxsplit=1)[0]
    return language if language in SUPPORTED_UI_LANGUAGES else "en"


UI_TEXT = {
    "balance": {
        "en": "Balance", "ru": "Баланс", "de": "Guthaben", "fr": "Solde",
        "it": "Saldo", "nl": "Saldo", "es": "Saldo", "pt": "Saldo",
    },
    "choose_section": {
        "en": "Choose a section using the buttons below.",
        "ru": "Выбери раздел кнопками ниже.",
        "de": "Wähle unten einen Bereich aus.",
        "fr": "Choisis une section avec les boutons ci-dessous.",
        "it": "Scegli una sezione con i pulsanti qui sotto.",
        "nl": "Kies hieronder een onderdeel met de knoppen.",
        "es": "Elige una sección con los botones de abajo.",
        "pt": "Escolha uma seção usando os botões abaixo.",
    },
    "shop": {
        "en": "Shop", "ru": "Магазин", "de": "Shop", "fr": "Boutique",
        "it": "Negozio", "nl": "Winkel", "es": "Tienda", "pt": "Loja",
    },
    "collection": {
        "en": "Gecko Collection", "ru": "Коллекция гекконов",
        "de": "Gecko-Sammlung", "fr": "Collection de geckos",
        "it": "Collezione di gechi", "nl": "Geckoverzameling",
        "es": "Colección de geckos", "pt": "Coleção de lagartixas",
    },
    "achievements": {
        "en": "Achievements", "ru": "Достижения", "de": "Erfolge",
        "fr": "Succès", "it": "Obiettivi", "nl": "Prestaties",
        "es": "Logros", "pt": "Conquistas",
    },
    "home": {
        "en": "Home", "ru": "Главное меню", "de": "Hauptmenü",
        "fr": "Menu principal", "it": "Menu principale",
        "nl": "Hoofdmenu", "es": "Menú principal", "pt": "Menu principal",
    },
    "shop_intro": {
        "en": "Choose a category below:", "ru": "Выбери категорию в меню ниже:",
        "de": "Wähle unten eine Kategorie:", "fr": "Choisis une catégorie ci-dessous :",
        "it": "Scegli una categoria qui sotto:", "nl": "Kies hieronder een categorie:",
        "es": "Elige una categoría abajo:", "pt": "Escolha uma categoria abaixo:",
    },
    "accessories": {
        "en": "Accessories", "ru": "Аксессуары", "de": "Accessoires",
        "fr": "Accessoires", "it": "Accessori", "nl": "Accessoires",
        "es": "Accesorios", "pt": "Acessórios",
    },
    "appearance": {
        "en": "Appearance", "ru": "Внешний вид", "de": "Aussehen",
        "fr": "Apparence", "it": "Aspetto", "nl": "Uiterlijk",
        "es": "Apariencia", "pt": "Aparência",
    },
    "home_items": {
        "en": "Homes & beds", "ru": "Домики и лежанки", "de": "Häuser & Betten",
        "fr": "Maisons et paniers", "it": "Case e cucce", "nl": "Huisjes en manden",
        "es": "Casitas y camas", "pt": "Casas e caminhas",
    },
    "toys": {
        "en": "Toys", "ru": "Игрушки", "de": "Spielzeug", "fr": "Jouets",
        "it": "Giocattoli", "nl": "Speelgoed", "es": "Juguetes", "pt": "Brinquedos",
    },
    "special": {
        "en": "Special items", "ru": "Особые предметы", "de": "Besondere Gegenstände",
        "fr": "Objets spéciaux", "it": "Oggetti speciali", "nl": "Speciale voorwerpen",
        "es": "Objetos especiales", "pt": "Itens especiais",
    },
    "accessories_desc": {
        "en": "Decorations and accessories for your virtual pet.",
        "ru": "Украшения и аксессуары для виртуальной кошки.",
        "de": "Dekorationen und Accessoires für dein virtuelles Haustier.",
        "fr": "Décorations et accessoires pour ton animal virtuel.",
        "it": "Decorazioni e accessori per il tuo animale virtuale.",
        "nl": "Versieringen en accessoires voor je virtuele huisdier.",
        "es": "Decoraciones y accesorios para tu mascota virtual.",
        "pt": "Decorações e acessórios para seu animal virtual.",
    },
    "appearance_desc": {
        "en": "Fur color and length.", "ru": "Цвет шерсти и её длина.",
        "de": "Fellfarbe und -länge.", "fr": "Couleur et longueur du pelage.",
        "it": "Colore e lunghezza del pelo.", "nl": "Vachtkleur en -lengte.",
        "es": "Color y longitud del pelaje.", "pt": "Cor e comprimento do pelo.",
    },
    "home_desc": {
        "en": "Houses, beds and cozy places.", "ru": "Домики, лежанки и уютные места.",
        "de": "Häuser, Betten und gemütliche Plätze.", "fr": "Maisons, paniers et endroits douillets.",
        "it": "Case, cucce e angoli accoglienti.", "nl": "Huisjes, manden en knusse plekjes.",
        "es": "Casitas, camas y rincones acogedores.", "pt": "Casas, caminhas e lugares aconchegantes.",
    },
    "toys_desc": {
        "en": "Toys and items to interact with your pet.",
        "ru": "Игрушки и предметы для взаимодействия с питомцем.",
        "de": "Spielzeug und Dinge zur Beschäftigung deines Haustiers.",
        "fr": "Jouets et objets pour interagir avec ton animal.",
        "it": "Giochi e oggetti per interagire con il tuo animale.",
        "nl": "Speelgoed en spullen om met je huisdier te spelen.",
        "es": "Juguetes y objetos para interactuar con tu mascota.",
        "pt": "Brinquedos e itens para interagir com seu animal.",
    },
    "special_desc": {
        "en": "Rare and themed items.", "ru": "Редкие и тематические предметы.",
        "de": "Seltene und thematische Gegenstände.", "fr": "Objets rares et thématiques.",
        "it": "Oggetti rari e a tema.", "nl": "Zeldzame en thematische voorwerpen.",
        "es": "Objetos raros y temáticos.", "pt": "Itens raros e temáticos.",
    },
    "catalog_pending": {
        "en": "The catalog and prices are not ready yet. Purchases do not spend Catnip.",
        "ru": "Каталог и цены ещё не утверждены. Покупки пока не списывают Catnip.",
        "de": "Katalog und Preise stehen noch nicht fest. Käufe geben noch kein Catnip aus.",
        "fr": "Le catalogue et les prix ne sont pas encore prêts. Aucun Catnip n'est dépensé.",
        "it": "Catalogo e prezzi non sono ancora pronti. Gli acquisti non consumano Catnip.",
        "nl": "De catalogus en prijzen zijn nog niet klaar. Aankopen kosten nog geen Catnip.",
        "es": "El catálogo y los precios aún no están listos. Las compras no gastan Catnip.",
        "pt": "O catálogo e os preços ainda não estão prontos. Compras não gastam Catnip.",
    },
    "total_caught": {
        "en": "Total caught", "ru": "Всего поймано", "de": "Insgesamt gefangen",
        "fr": "Total capturé", "it": "Totale catturato", "nl": "Totaal gevangen",
        "es": "Total capturado", "pt": "Total capturado",
    },
    "species": {
        "en": "Species", "ru": "Видов", "de": "Arten", "fr": "Espèces",
        "it": "Specie", "nl": "Soorten", "es": "Especies", "pt": "Espécies",
    },
    "in_collection": {
        "en": "In collection", "ru": "В коллекции", "de": "In der Sammlung",
        "fr": "Dans la collection", "it": "Nella collezione", "nl": "In verzameling",
        "es": "En la colección", "pt": "Na coleção",
    },
    "catch_reward": {
        "en": "Catch reward", "ru": "Награда за поимку", "de": "Fangbelohnung",
        "fr": "Récompense de capture", "it": "Ricompensa cattura",
        "nl": "Vangstbeloning", "es": "Recompensa de captura", "pt": "Recompensa de captura",
    },
    "collection_empty": {
        "en": "Your collection is empty. Go on a hunt!",
        "ru": "Коллекция пока пуста. Отправляйся на охоту!",
        "de": "Deine Sammlung ist leer. Geh auf die Jagd!",
        "fr": "Ta collection est vide. Pars à la chasse !",
        "it": "La tua collezione è vuota. Vai a caccia!",
        "nl": "Je verzameling is leeg. Ga op jacht!",
        "es": "Tu colección está vacía. ¡Sal de caza!",
        "pt": "Sua coleção está vazia. Vá caçar!",
    },
    "unlocked_count": {
        "en": "Achievements unlocked", "ru": "Получено достижений",
        "de": "Erfolge freigeschaltet", "fr": "Succès débloqués",
        "it": "Obiettivi sbloccati", "nl": "Prestaties ontgrendeld",
        "es": "Logros desbloqueados", "pt": "Conquistas desbloqueadas",
    },
    "your_rewards": {
        "en": "Your rewards", "ru": "Твои награды", "de": "Deine Belohnungen",
        "fr": "Tes récompenses", "it": "Le tue ricompense", "nl": "Jouw beloningen",
        "es": "Tus recompensas", "pt": "Suas recompensas",
    },
    "no_achievements": {
        "en": "No achievements yet", "ru": "Пока нет достижений",
        "de": "Noch keine Erfolge", "fr": "Pas encore de succès",
        "it": "Nessun obiettivo ancora", "nl": "Nog geen prestaties",
        "es": "Aún no hay logros", "pt": "Ainda não há conquistas",
    },
    "achievement_hint": {
        "en": "Catch geckos and grow your collection to earn rewards.",
        "ru": "Лови гекконов и развивай коллекцию, чтобы получать награды.",
        "de": "Fange Geckos und erweitere deine Sammlung, um Belohnungen zu erhalten.",
        "fr": "Attrape des geckos et agrandis ta collection pour gagner des récompenses.",
        "it": "Cattura gechi e amplia la collezione per ottenere ricompense.",
        "nl": "Vang gekko's en breid je verzameling uit om beloningen te verdienen.",
        "es": "Atrapa geckos y amplía tu colección para conseguir recompensas.",
        "pt": "Capture lagartixas e amplie sua coleção para ganhar recompensas.",
    },
}


def ui_text(interaction, key: str) -> str:
    language = get_user_language(interaction)
    translations = UI_TEXT.get(key, {})
    return translations.get(language) or translations.get("en") or key


UI_TEXT.update({
    "catch_gecko": {"en":"Catch the Gecko!","ru":"Поймать геккона!","de":"Gecko fangen!","fr":"Attraper le gecko !","it":"Cattura il geco!","nl":"Vang de gekko!","es":"¡Atrapa al gecko!","pt":"Capture a lagartixa!"},
    "invite_player": {"en":"Invite a player","ru":"Пригласить игрока","de":"Spieler einladen","fr":"Inviter un joueur","it":"Invita un giocatore","nl":"Nodig een speler uit","es":"Invitar a un jugador","pt":"Convidar um jogador"},
    "choose_invitee": {"en":"Choose a member to invite","ru":"Выбери участника для приглашения","de":"Wähle ein Mitglied zum Einladen","fr":"Choisis un membre à inviter","it":"Scegli un membro da invitare","nl":"Kies een lid om uit te nodigen","es":"Elige a un miembro para invitar","pt":"Escolha um membro para convidar"},
    "choose_player": {"en":"Choose who to invite to","ru":"Выбери, кого пригласить в игру","de":"Wähle aus, wen du einladen möchtest","fr":"Choisis qui inviter à","it":"Scegli chi invitare a","nl":"Kies wie je wilt uitnodigen voor","es":"Elige a quién invitar a","pt":"Escolha quem convidar para"},
    "accept": {"en":"Accept","ru":"Принять","de":"Annehmen","fr":"Accepter","it":"Accetta","nl":"Accepteren","es":"Aceptar","pt":"Aceitar"},
    "decline": {"en":"Decline","ru":"Отклонить","de":"Ablehnen","fr":"Refuser","it":"Rifiuta","nl":"Weigeren","es":"Rechazar","pt":"Recusar"},
    "invite_only": {"en":"This invitation is for the selected player only.","ru":"Это приглашение предназначено только выбранному игроку.","de":"Diese Einladung ist nur für den ausgewählten Spieler.","fr":"Cette invitation est réservée au joueur choisi.","it":"Questo invito è riservato al giocatore selezionato.","nl":"Deze uitnodiging is alleen voor de geselecteerde speler.","es":"Esta invitación es solo para el jugador seleccionado.","pt":"Este convite é apenas para o jogador selecionado."},
    "invite_accepted": {"en":"🎮 Invitation accepted — the game starts now!","ru":"🎮 Приглашение принято — игра начинается!","de":"🎮 Einladung angenommen — das Spiel beginnt!","fr":"🎮 Invitation acceptée — la partie commence !","it":"🎮 Invito accettato — la partita inizia!","nl":"🎮 Uitnodiging geaccepteerd — het spel begint!","es":"🎮 Invitación aceptada — ¡empieza el juego!","pt":"🎮 Convite aceito — o jogo começa!"},
    "invite_declined": {"en":"The game invitation was declined.","ru":"Приглашение в игру отклонено.","de":"Die Spieleinladung wurde abgelehnt.","fr":"L'invitation au jeu a été refusée.","it":"L'invito al gioco è stato rifiutato.","nl":"De speluitnodiging is geweigerd.","es":"Se rechazó la invitación al juego.","pt":"O convite para o jogo foi recusado."},
    "invite_expired": {"en":"⌛ This game invitation expired.","ru":"⌛ Срок действия приглашения истёк.","de":"⌛ Diese Spieleinladung ist abgelaufen.","fr":"⌛ Cette invitation a expiré.","it":"⌛ L'invito è scaduto.","nl":"⌛ Deze speluitnodiging is verlopen.","es":"⌛ Esta invitación ha caducado.","pt":"⌛ Este convite expirou."},
    "choose_human": {"en":"Choose another human member.","ru":"Выбери другого участника, не бота и не себя.","de":"Wähle ein anderes menschliches Mitglied.","fr":"Choisis un autre membre humain.","it":"Scegli un altro membro umano.","nl":"Kies een ander menselijk lid.","es":"Elige a otro miembro humano.","pt":"Escolha outro membro humano."},
    "invitation_sent": {"en":"Invitation sent to","ru":"Приглашение отправлено участнику","de":"Einladung gesendet an","fr":"Invitation envoyée à","it":"Invito inviato a","nl":"Uitnodiging verzonden naar","es":"Invitación enviada a","pt":"Convite enviado para"},
    "hunt_ended": {"en":"This gecko hunt has ended. Wait for the next one!","ru":"Охота завершилась. Дождись следующей!","de":"Diese Gecko-Jagd ist vorbei. Warte auf die nächste!","fr":"Cette chasse est terminée. Attends la prochaine !","it":"Questa caccia è finita. Attendi la prossima!","nl":"Deze gekkojacht is afgelopen. Wacht op de volgende!","es":"¡Esta caza terminó. Espera la siguiente!","pt":"Esta caça terminou. Aguarde a próxima!"},
    "already_caught": {"en":"This gecko has already been caught!","ru":"Этого геккона уже поймали!","de":"Dieser Gecko wurde bereits gefangen!","fr":"Ce gecko a déjà été attrapé !","it":"Questo geco è già stato catturato!","nl":"Deze gekko is al gevangen!","es":"¡Este gecko ya fue atrapado!","pt":"Esta lagartixa já foi capturada!"},
    "balance_label": {"en":"Balance","ru":"Баланс","de":"Guthaben","fr":"Solde","it":"Saldo","nl":"Saldo","es":"Saldo","pt":"Saldo"},
    "achievement_unlocked": {"en":"achievement(s) unlocked!","ru":"новых достижений получено!","de":"Erfolg(e) freigeschaltet!","fr":"succès débloqué(s) !","it":"obiettivi sbloccati!","nl":"prestatie(s) ontgrendeld!","es":"¡logro(s) desbloqueado(s)!","pt":"conquista(s) desbloqueada(s)!"},
    "daily_tasks_title": {"en":"🎯 Your daily Catnip tasks","ru":"🎯 Твои ежедневные задания на кошачью мяту","de":"🎯 Deine täglichen Catnip-Aufgaben","fr":"🎯 Tes tâches Catnip quotidiennes","it":"🎯 Le tue attività Catnip giornaliere","nl":"🎯 Je dagelijkse Catnip-taken","es":"🎯 Tus tareas diarias de Catnip","pt":"🎯 Suas tarefas diárias de Catnip"},
    "daily_reset": {"en":"(reset at 00:00 Moscow time)","ru":"(сброс в 00:00 по Москве)","de":"(Zurücksetzung um 00:00 Uhr Moskauer Zeit)","fr":"(réinitialisation à 00 h, heure de Moscou)","it":"(ripristino alle 00:00, ora di Mosca)","nl":"(reset om 00:00 Moskouse tijd)","es":"(reinicio a las 00:00, hora de Moscú)","pt":"(reinicia às 00:00, horário de Moscou)"},
    "completed": {"en":"completed","ru":"выполнено","de":"abgeschlossen","fr":"terminé","it":"completato","nl":"voltooid","es":"completado","pt":"concluído"},
    "not_completed": {"en":"not completed","ru":"не выполнено","de":"nicht abgeschlossen","fr":"non terminé","it":"non completato","nl":"niet voltooid","es":"no completado","pt":"não concluído"},
    "your_catnip_balance": {"en":"🐾 Your Catnip balance","ru":"🐾 Твой баланс кошачьей мяты","de":"🐾 Dein Catnip-Guthaben","fr":"🐾 Ton solde Catnip","it":"🐾 Il tuo saldo Catnip","nl":"🐾 Je Catnip-saldo","es":"🐾 Tu saldo de Catnip","pt":"🐾 Seu saldo de Catnip"},
    "earn_catnip_hint": {"en":"Earn Catnip by sharing photos, videos, and YouTube/Facebook links in the community media channels.","ru":"Получай кошачью мяту за фотографии, видео и ссылки YouTube/Facebook в тематических каналах сообщества.","de":"Verdiene Catnip durch Fotos, Videos und YouTube-/Facebook-Links in den Medienkanälen.","fr":"Gagne du Catnip en partageant des photos, vidéos et liens YouTube/Facebook dans les salons médias.","it":"Ottieni Catnip condividendo foto, video e link YouTube/Facebook nei canali media.","nl":"Verdien Catnip door foto's, video's en YouTube-/Facebook-links te delen in mediakanalen.","es":"Gana Catnip compartiendo fotos, vídeos y enlaces de YouTube/Facebook en los canales multimedia.","pt":"Ganhe Catnip compartilhando fotos, vídeos e links do YouTube/Facebook nos canais de mídia."},
    "no_activity": {"en":"📜 You don't have any recorded Catnip activity yet.","ru":"📜 Пока нет записей о начислении кошачьей мяты.","de":"📜 Du hast noch keine aufgezeichneten Catnip-Aktivitäten.","fr":"📜 Aucune activité Catnip n'a encore été enregistrée.","it":"📜 Non hai ancora attività Catnip registrate.","nl":"📜 Er is nog geen Catnip-activiteit geregistreerd.","es":"📜 Aún no tienes actividad de Catnip registrada.","pt":"📜 Você ainda não tem atividades de Catnip registradas."},
    "latest_activity": {"en":"📜 Your latest Catnip activity","ru":"📜 Последние операции с кошачьей мятой","de":"📜 Deine letzten Catnip-Aktivitäten","fr":"📜 Tes dernières activités Catnip","it":"📜 Le tue ultime attività Catnip","nl":"📜 Je laatste Catnip-activiteiten","es":"📜 Tu actividad reciente de Catnip","pt":"📜 Suas atividades recentes de Catnip"},
    "media_reward": {"en":"Shared a photo, video, or YouTube/Facebook link","ru":"Опубликованы фото, видео или ссылка YouTube/Facebook","de":"Foto, Video oder YouTube-/Facebook-Link geteilt","fr":"Photo, vidéo ou lien YouTube/Facebook partagé","it":"Condivisa una foto, un video o un link YouTube/Facebook","nl":"Foto, video of YouTube-/Facebook-link gedeeld","es":"Compartió una foto, vídeo o enlace de YouTube/Facebook","pt":"Compartilhou foto, vídeo ou link do YouTube/Facebook"},
    "gecko_caught": {"en":"Caught a gecko","ru":"Пойман геккон","de":"Gecko gefangen","fr":"Gecko attrapé","it":"Geco catturato","nl":"Gekko gevangen","es":"Gecko atrapado","pt":"Lagartixa capturada"},
    "activity_reward": {"en":"Activity reward","ru":"Награда за активность","de":"Aktivitätsbelohnung","fr":"Récompense d'activité","it":"Ricompensa attività","nl":"Activiteitsbeloning","es":"Recompensa por actividad","pt":"Recompensa por atividade"},
    "no_valid_history": {"en":"📜 No valid Catnip history entries were found.","ru":"📜 Подходящих записей в истории кошачьей мяты не найдено.","de":"📜 Keine gültigen Catnip-Verlaufseinträge gefunden.","fr":"📜 Aucune entrée valide dans l'historique Catnip.","it":"📜 Nessuna voce valida nella cronologia Catnip.","nl":"📜 Geen geldige Catnip-geschiedenis gevonden.","es":"📜 No se encontraron registros válidos de Catnip.","pt":"📜 Nenhum registro válido de Catnip encontrado."},
})


UI_TEXT.update({
    "task_photo": {"en":"Post a photo","ru":"Опубликовать фотографию","de":"Ein Foto posten","fr":"Publier une photo","it":"Pubblicare una foto","nl":"Een foto plaatsen","es":"Publicar una foto","pt":"Publicar uma foto"},
    "task_video": {"en":"Share a video","ru":"Поделиться видео","de":"Ein Video teilen","fr":"Partager une vidéo","it":"Condividere un video","nl":"Een video delen","es":"Compartir un vídeo","pt":"Compartilhar um vídeo"},
    "task_social_link": {"en":"Share a YouTube/Facebook link","ru":"Поделиться ссылкой YouTube/Facebook","de":"Einen YouTube-/Facebook-Link teilen","fr":"Partager un lien YouTube/Facebook","it":"Condividere un link YouTube/Facebook","nl":"Een YouTube-/Facebook-link delen","es":"Compartir un enlace de YouTube/Facebook","pt":"Compartilhar um link do YouTube/Facebook"},
    "caught_gecko_message": {
        "en":"🎉 **{member}** caught the {gecko} and earned **+{reward} Catnip**!",
        "ru":"🎉 **{member}** поймал геккона «{gecko}» и получил **+{reward} кошачьей мяты**!",
        "de":"🎉 **{member}** hat den {gecko} gefangen und **+{reward} Catnip** erhalten!",
        "fr":"🎉 **{member}** a attrapé le {gecko} et gagné **+{reward} Catnip** !",
        "it":"🎉 **{member}** ha catturato {gecko} e ha ottenuto **+{reward} Catnip**!",
        "nl":"🎉 **{member}** ving de {gecko} en verdiende **+{reward} Catnip**!",
        "es":"🎉 **{member}** atrapó al {gecko} y ganó **+{reward} Catnip**.",
        "pt":"🎉 **{member}** capturou a lagartixa {gecko} e ganhou **+{reward} Catnip**!",
    },
    "hunt_ended": {
        "en":"This gecko hunt has ended. Wait for the next one!","ru":"Охота завершилась. Дождись следующей!",
        "de":"Diese Gecko-Jagd ist vorbei. Warte auf die nächste!","fr":"Cette chasse est terminée. Attends la prochaine !",
        "it":"Questa caccia è finita. Attendi la prossima!","nl":"Deze gekkojacht is afgelopen. Wacht op de volgende!",
        "es":"¡Esta caza terminó. Espera la siguiente!","pt":"Esta caça terminou. Aguarde a próxima!",
    },
})


UI_TEXT.update({
    "collection_member_empty": {
        "en":"🦎 {member} hasn't caught any geckos yet.","ru":"🦎 У участника {member} пока нет пойманных гекконов.",
        "de":"🦎 {member} hat noch keine Geckos gefangen.","fr":"🦎 {member} n'a encore attrapé aucun gecko.",
        "it":"🦎 {member} non ha ancora catturato gechi.","nl":"🦎 {member} heeft nog geen gekko's gevangen.",
        "es":"🦎 {member} aún no ha atrapado ningún gecko.","pt":"🦎 {member} ainda não capturou nenhuma lagartixa."
    },
    "collection_title_member": {
        "en":"🦎 {member}'s Gecko Collection","ru":"🦎 Коллекция гекконов участника {member}",
        "de":"🦎 Geckosammlung von {member}","fr":"🦎 Collection de geckos de {member}",
        "it":"🦎 Collezione di gechi di {member}","nl":"🦎 Geckoverzameling van {member}",
        "es":"🦎 Colección de geckos de {member}","pt":"🦎 Coleção de lagartixas de {member}"
    },
    "total_geckos_caught": {
        "en":"Total geckos caught","ru":"Всего поймано гекконов","de":"Insgesamt gefangene Geckos",
        "fr":"Total de geckos attrapés","it":"Totale gechi catturati","nl":"Totaal gevangen gekko's",
        "es":"Total de geckos atrapados","pt":"Total de lagartixas capturadas"
    },
    "geckos_in_collection": {
        "en":"{count} in collection","ru":"В коллекции: {count}","de":"{count} in der Sammlung",
        "fr":"{count} dans la collection","it":"{count} nella collezione","nl":"{count} in de verzameling",
        "es":"{count} en la colección","pt":"{count} na coleção"
    },
    "catch_reward_per_catch": {
        "en":"Catnip reward per catch","ru":"Награда кошачьей мятой за поимку",
        "de":"Catnip-Belohnung pro Fang","fr":"Récompense Catnip par capture",
        "it":"Ricompensa Catnip per cattura","nl":"Catnip-beloning per vangst",
        "es":"Recompensa de Catnip por captura","pt":"Recompensa de Catnip por captura"
    },
    "achievements_title_count": {
        "en":"🏅 Achievements — {count} unlocked","ru":"🏅 Достижения — получено: {count}",
        "de":"🏅 Erfolge — {count} freigeschaltet","fr":"🏅 Succès — {count} débloqués",
        "it":"🏅 Obiettivi — {count} sbloccati","nl":"🏅 Prestaties — {count} ontgrendeld",
        "es":"🏅 Logros — {count} desbloqueados","pt":"🏅 Conquistas — {count} desbloqueadas"
    },
    "first_catch_time": {
        "en":"First catch: {time}","ru":"Первая поимка: {time}","de":"Erster Fang: {time}",
        "fr":"Première capture : {time}","it":"Prima cattura: {time}","nl":"Eerste vangst: {time}",
        "es":"Primera captura: {time}","pt":"Primeira captura: {time}"
    },
    "gecko_top_empty": {
        "en":"🦎 The Gecko Collection is empty. Catch a gecko to become the first collector!",
        "ru":"🦎 Коллекция гекконов пуста. Поймай геккона и стань первым коллекционером!",
        "de":"🦎 Die Geckosammlung ist leer. Fange einen Gecko und werde der erste Sammler!",
        "fr":"🦎 La collection est vide. Attrape un gecko pour devenir le premier collectionneur !",
        "it":"🦎 La collezione è vuota. Cattura un geco e diventa il primo collezionista!",
        "nl":"🦎 De geckoverzameling is leeg. Vang een gekko en word de eerste verzamelaar!",
        "es":"🦎 La colección está vacía. ¡Atrapa un gecko y sé el primer coleccionista!",
        "pt":"🦎 A coleção está vazia. Capture uma lagartixa e seja o primeiro colecionador!"
    },
    "gecko_top_title": {
        "en":"🏆 Gecko Collectors — Top 10","ru":"🏆 Коллекционеры гекконов — топ-10",
        "de":"🏆 Gecko-Sammler — Top 10","fr":"🏆 Collectionneurs de geckos — Top 10",
        "it":"🏆 Collezionisti di gechi — Top 10","nl":"🏆 Gecko-verzamelaars — Top 10",
        "es":"🏆 Coleccionistas de geckos — Top 10","pt":"🏆 Colecionadores de lagartixas — Top 10"
    },
})


UI_TEXT.update({
    "owner_check_failed": {
        "en":"⛔ Could not verify the bot owner. Please try again later.","ru":"⛔ Не удалось проверить владельца бота. Попробуй позже.",
        "de":"⛔ Der Bot-Eigentümer konnte nicht überprüft werden. Bitte versuche es später erneut.",
        "fr":"⛔ Impossible de vérifier le propriétaire du bot. Réessaie plus tard.",
        "it":"⛔ Impossibile verificare il proprietario del bot. Riprova più tardi.",
        "nl":"⛔ De eigenaar van de bot kon niet worden gecontroleerd. Probeer het later opnieuw.",
        "es":"⛔ No se pudo verificar al propietario del bot. Inténtalo más tarde.",
        "pt":"⛔ Não foi possível verificar o proprietário do bot. Tente novamente mais tarde."
    },
    "owner_only": {
        "en":"⛔ This command is available to the PolyLizard owner only.","ru":"⛔ Эта команда доступна только владельцу PolyLizard.",
        "de":"⛔ Dieser Befehl ist nur für den Eigentümer von PolyLizard verfügbar.",
        "fr":"⛔ Cette commande est réservée au propriétaire de PolyLizard.",
        "it":"⛔ Questo comando è disponibile solo per il proprietario di PolyLizard.",
        "nl":"⛔ Dit commando is alleen beschikbaar voor de eigenaar van PolyLizard.",
        "es":"⛔ Este comando solo está disponible para el propietario de PolyLizard.",
        "pt":"⛔ Este comando está disponível apenas para o proprietário do PolyLizard."
    },
    "unknown_gecko_species": {
        "en":"⛔ Unknown gecko species. Choose an option from the command suggestions.",
        "ru":"⛔ Неизвестный вид геккона. Выбери вариант из подсказок команды.",
        "de":"⛔ Unbekannte Gecko-Art. Wähle eine Option aus den Befehlsvorschlägen.",
        "fr":"⛔ Espèce de gecko inconnue. Choisis une option parmi les suggestions.",
        "it":"⛔ Specie di geco sconosciuta. Scegli un'opzione dai suggerimenti.",
        "nl":"⛔ Onbekende gekkosoort. Kies een optie uit de opdrachtsuggesties.",
        "es":"⛔ Especie de gecko desconocida. Elige una opción de las sugerencias.",
        "pt":"⛔ Espécie de lagartixa desconhecida. Escolha uma opção nas sugestões."
    },
    "gecko_gift_success": {
        "en":"🎁 Given to {member}: **{quantity} × {species}**.\nThis species in their collection now: **{count}**.\nThe geckos were created additionally: the owner's inventory is unchanged. No catches, Catnip, or catch achievements are awarded.",
        "ru":"🎁 Выдано участнику {member}: **{quantity} × {species}**.\nТеперь в его коллекции этого вида: **{count}**.\nГекконы созданы дополнительно: запас владельца не меняется. Поимки, кошачья мята и достижения за поимку не начисляются.",
        "de":"🎁 An {member} vergeben: **{quantity} × {species}**.\nIn der Sammlung jetzt: **{count}**.\nDie Geckos werden zusätzlich erstellt; der Bestand des Eigentümers bleibt unverändert. Es gibt keine Fang-, Catnip- oder Fang-Erfolgsbelohnungen.",
        "fr":"🎁 Attribué à {member} : **{quantity} × {species}**.\nDans sa collection : **{count}**.\nLes geckos sont créés en supplément : l'inventaire du propriétaire ne change pas. Aucun bonus de capture, Catnip ou succès de capture n'est accordé.",
        "it":"🎁 Assegnato a {member}: **{quantity} × {species}**.\nNella sua collezione: **{count}**.\nI gechi vengono creati in aggiunta: l'inventario del proprietario non cambia. Non vengono assegnati catture, Catnip o obiettivi di cattura.",
        "nl":"🎁 Gegeven aan {member}: **{quantity} × {species}**.\nNu in de verzameling: **{count}**.\nDe gekko's worden extra aangemaakt; de voorraad van de eigenaar blijft gelijk. Er worden geen vangsten, Catnip of vangstprestaties toegekend.",
        "es":"🎁 Entregado a {member}: **{quantity} × {species}**.\nAhora en su colección: **{count}**.\nLos geckos se crean adicionalmente: el inventario del propietario no cambia. No se conceden capturas, Catnip ni logros de captura.",
        "pt":"🎁 Entregue a {member}: **{quantity} × {species}**.\nAgora na coleção: **{count}**.\nAs lagartixas são criadas adicionalmente: o inventário do proprietário não muda. Não são concedidas capturas, Catnip ou conquistas de captura."
    }
})


UI_TEXT.update({
    "catnip_top_empty": {
        "en":"🏆 The Catnip leaderboard is empty. Share photos, videos, or YouTube/Facebook links to earn Catnip!",
        "ru":"🏆 Таблица Catnip пока пуста. Публикуй фотографии, видео или ссылки YouTube/Facebook, чтобы получать кошачью мяту!",
        "de":"🏆 Die Catnip-Rangliste ist leer. Teile Fotos, Videos oder YouTube-/Facebook-Links, um Catnip zu verdienen!",
        "fr":"🏆 Le classement Catnip est vide. Partage des photos, vidéos ou liens YouTube/Facebook pour gagner du Catnip !",
        "it":"🏆 La classifica Catnip è vuota. Condividi foto, video o link YouTube/Facebook per ottenere Catnip!",
        "nl":"🏆 De Catnip-ranglijst is leeg. Deel foto's, video's of YouTube-/Facebook-links om Catnip te verdienen!",
        "es":"🏆 La clasificación de Catnip está vacía. ¡Comparte fotos, vídeos o enlaces de YouTube/Facebook para ganar Catnip!",
        "pt":"🏆 A classificação de Catnip está vazia. Compartilhe fotos, vídeos ou links do YouTube/Facebook para ganhar Catnip!"
    },
    "catnip_top_title": {
        "en":"🏆 Catnip Leaderboard — Top 10","ru":"🏆 Таблица лидеров Catnip — топ-10",
        "de":"🏆 Catnip-Rangliste — Top 10","fr":"🏆 Classement Catnip — Top 10",
        "it":"🏆 Classifica Catnip — Top 10","nl":"🏆 Catnip-ranglijst — Top 10",
        "es":"🏆 Clasificación de Catnip — Top 10","pt":"🏆 Classificação de Catnip — Top 10"
    }
})
