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


UI_TEXT.update({
    "game_not_player": {
        "en":"This match is only for the two invited players.","ru":"Эта игра доступна только двум приглашённым игрокам.",
        "de":"Dieses Spiel ist nur für die beiden eingeladenen Spieler.","fr":"Cette partie est réservée aux deux joueurs invités.",
        "it":"Questa partita è riservata ai due giocatori invitati.","nl":"Deze wedstrijd is alleen voor de twee uitgenodigde spelers.",
        "es":"Esta partida es solo para los dos jugadores invitados.","pt":"Esta partida é apenas para os dois jogadores convidados."
    },
    "game_already_chosen": {
        "en":"You have already made your choice.","ru":"Ты уже сделал свой выбор.",
        "de":"Du hast deine Wahl bereits getroffen.","fr":"Tu as déjà fait ton choix.",
        "it":"Hai già fatto la tua scelta.","nl":"Je hebt je keuze al gemaakt.",
        "es":"Ya has hecho tu elección.","pt":"Você já fez sua escolha."
    },
    "game_choice_locked": {
        "en":"Your choice is locked in: {choice}. Waiting for the other player.",
        "ru":"Твой выбор принят: {choice}. Ожидаем второго игрока.",
        "de":"Deine Wahl steht fest: {choice}. Wir warten auf den anderen Spieler.",
        "fr":"Ton choix est enregistré : {choice}. En attente de l'autre joueur.",
        "it":"La tua scelta è confermata: {choice}. In attesa dell'altro giocatore.",
        "nl":"Je keuze staat vast: {choice}. Wachten op de andere speler.",
        "es":"Tu elección está registrada: {choice}. Esperando al otro jugador.",
        "pt":"Sua escolha foi registrada: {choice}. Aguardando o outro jogador."
    },
    "game_tie": {
        "en":"🤝 It's a tie!","ru":"🤝 Ничья!","de":"🤝 Unentschieden!","fr":"🤝 Égalité !",
        "it":"🤝 Pareggio!","nl":"🤝 Gelijkspel!","es":"🤝 ¡Empate!","pt":"🤝 Empate!"
    },
    "game_result_title": {
        "en":"🪨 Rock, Paper, Scissors — Result","ru":"🪨 Камень, ножницы, бумага — результат",
        "de":"🪨 Stein, Schere, Papier — Ergebnis","fr":"🪨 Pierre, feuille, ciseaux — résultat",
        "it":"🪨 Sasso, carta, forbici — risultato","nl":"🪨 Steen, papier, schaar — resultaat",
        "es":"🪨 Piedra, papel o tijera — resultado","pt":"🪨 Pedra, papel e tesoura — resultado"
    },
    "game_choices_complete": {
        "en":"Both choices are in — the result is posted in the game channel!",
        "ru":"Оба игрока сделали выбор — результат опубликован в игровом канале!",
        "de":"Beide haben gewählt — das Ergebnis steht im Spielkanal!",
        "fr":"Les deux joueurs ont choisi — le résultat est publié dans le salon de jeu !",
        "it":"Entrambi hanno scelto: il risultato è nel canale di gioco!",
        "nl":"Beide spelers hebben gekozen — de uitslag staat in het gamekanaal!",
        "es":"Ambos han elegido: ¡el resultado está en el canal del juego!",
        "pt":"Ambos escolheram — o resultado foi publicado no canal do jogo!"
    },
    "game_expired": {
        "en":"⏰ This match expired.","ru":"⏰ Время игры истекло.","de":"⏰ Dieses Spiel ist abgelaufen.",
        "fr":"⏰ Cette partie a expiré.","it":"⏰ La partita è scaduta.","nl":"⏰ Deze wedstrijd is verlopen.",
        "es":"⏰ Esta partida ha caducado.","pt":"⏰ Esta partida expirou."
    },
    "game_ended": {
        "en":"This match has ended.","ru":"Эта игра уже завершена.","de":"Dieses Spiel ist beendet.",
        "fr":"Cette partie est terminée.","it":"Questa partita è terminata.","nl":"Deze wedstrijd is afgelopen.",
        "es":"Esta partida ha terminado.","pt":"Esta partida terminou."
    },
    "game_not_turn": {
        "en":"It's not your turn.","ru":"Сейчас не твой ход.","de":"Du bist noch nicht an der Reihe.",
        "fr":"Ce n'est pas ton tour.","it":"Non è il tuo turno.","nl":"Je bent nog niet aan de beurt.",
        "es":"No es tu turno.","pt":"Não é a sua vez."
    },
    "game_square_taken": {
        "en":"That square is already occupied.","ru":"Эта клетка уже занята.","de":"Dieses Feld ist bereits belegt.",
        "fr":"Cette case est déjà occupée.","it":"Questa casella è già occupata.","nl":"Dit vakje is al bezet.",
        "es":"Esa casilla ya está ocupada.","pt":"Essa casa já está ocupada."
    },
    "game_draw": {
        "en":"🤝 It's a draw!","ru":"🤝 Ничья!","de":"🤝 Unentschieden!","fr":"🤝 Match nul !",
        "it":"🤝 Pareggio!","nl":"🤝 Gelijkspel!","es":"🤝 ¡Empate!","pt":"🤝 Empate!"
    },
    "game_current_turn": {
        "en":"Current turn:","ru":"Сейчас ходит:","de":"Am Zug:","fr":"Au tour de :",
        "it":"Turno di:","nl":"Aan de beurt:","es":"Turno de:","pt":"Vez de:"
    },
    "game_expired_rps": {
        "en":"⏰ This Rock, Paper, Scissors match expired.","ru":"⏰ Время игры «Камень, ножницы, бумага» истекло.",
        "de":"⏰ Dieses Stein-Schere-Papier-Spiel ist abgelaufen.","fr":"⏰ Cette partie de pierre-feuille-ciseaux a expiré.",
        "it":"⏰ La partita a sasso-carta-forbici è scaduta.","nl":"⏰ Deze steen-papier-schaarwedstrijd is verlopen.",
        "es":"⏰ Esta partida de piedra, papel o tijera ha caducado.","pt":"⏰ Esta partida de pedra, papel e tesoura expirou."
    },
    "game_invite_accepted": {
        "en":"🎮 Invitation accepted — the game starts now!","ru":"🎮 Приглашение принято — игра начинается!",
        "de":"🎮 Einladung angenommen — das Spiel beginnt jetzt!","fr":"🎮 Invitation acceptée — la partie commence !",
        "it":"🎮 Invito accettato — la partita inizia!","nl":"🎮 Uitnodiging geaccepteerd — het spel begint nu!",
        "es":"🎮 Invitación aceptada — ¡empieza el juego!","pt":"🎮 Convite aceito — o jogo começa agora!"
    },
    "game_invite_declined": {
        "en":"The game invitation was declined.","ru":"Приглашение в игру отклонено.",
        "de":"Die Spieleinladung wurde abgelehnt.","fr":"L'invitation au jeu a été refusée.",
        "it":"L'invito al gioco è stato rifiutato.","nl":"De speluitnodiging is geweigerd.",
        "es":"Se rechazó la invitación al juego.","pt":"O convite para o jogo foi recusado."
    },
    "game_invite_expired": {
        "en":"⌛ This game invitation expired.","ru":"⌛ Срок действия приглашения истёк.",
        "de":"⌛ Diese Spieleinladung ist abgelaufen.","fr":"⌛ Cette invitation a expiré.",
        "it":"⌛ L'invito è scaduto.","nl":"⌛ Deze speluitnodiging is verlopen.",
        "es":"⌛ Esta invitación ha caducado.","pt":"⌛ Este convite expirou."
    },
    "game_choose_human": {
        "en":"Choose another human member.","ru":"Выбери другого участника, не бота и не себя.",
        "de":"Wähle ein anderes menschliches Mitglied.","fr":"Choisis un autre membre humain.",
        "it":"Scegli un altro membro umano.","nl":"Kies een ander menselijk lid.",
        "es":"Elige a otro miembro humano.","pt":"Escolha outro membro humano."
    },
    "game_invitation_title": {
        "en":"🎮 {game} invitation","ru":"🎮 Приглашение в игру «{game}»",
        "de":"🎮 Einladung zu {game}","fr":"🎮 Invitation à {game}",
        "it":"🎮 Invito a {game}","nl":"🎮 Uitnodiging voor {game}",
        "es":"🎮 Invitación a {game}","pt":"🎮 Convite para {game}"
    },
    "game_invitation_body": {
        "en":"<@{member}> invited you to play **{game}**.\n\nAccept or decline the invitation below.",
        "ru":"Участник <@{member}> приглашает тебя сыграть в **{game}**.\n\nПрими или отклони приглашение кнопками ниже.",
        "de":"<@{member}> hat dich zu **{game}** eingeladen.\n\nNimm die Einladung unten an oder lehne sie ab.",
        "fr":"<@{member}> t'invite à jouer à **{game}**.\n\nAccepte ou refuse l'invitation ci-dessous.",
        "it":"<@{member}> ti ha invitato a giocare a **{game}**.\n\nAccetta o rifiuta l'invito qui sotto.",
        "nl":"<@{member}> heeft je uitgenodigd voor **{game}**.\n\nAccepteer of weiger de uitnodiging hieronder.",
        "es":"<@{member}> te ha invitado a jugar a **{game}**.\n\nAcepta o rechaza la invitación abajo.",
        "pt":"<@{member}> convidou você para jogar **{game}**.\n\nAceite ou recuse o convite abaixo."
    },
    "game_invitation_sent": {
        "en":"Invitation sent to {member}.","ru":"Приглашение отправлено участнику {member}.",
        "de":"Einladung gesendet an {member}.","fr":"Invitation envoyée à {member}.",
        "it":"Invito inviato a {member}.","nl":"Uitnodiging verzonden naar {member}.",
        "es":"Invitación enviada a {member}.","pt":"Convite enviado para {member}."
    },
    "game_rps_instructions": {
        "en":"Both players: choose privately. Choices are revealed when both have selected. The match expires after 3 minutes.",
        "ru":"Оба игрока выбирают тайно. Выборы откроются, когда оба сделают ход. Игра завершится через 3 минуты.",
        "de":"Beide Spieler wählen geheim. Die Auswahl wird angezeigt, sobald beide gewählt haben. Das Spiel endet nach 3 Minuten.",
        "fr":"Les deux joueurs choisissent en privé. Les choix sont révélés lorsque les deux ont choisi. La partie expire après 3 minutes.",
        "it":"Entrambi scelgono in privato. Le scelte vengono mostrate quando entrambi hanno scelto. La partita scade dopo 3 minuti.",
        "nl":"Beide spelers kiezen privé. De keuzes worden getoond zodra beiden hebben gekozen. De wedstrijd verloopt na 3 minuten.",
        "es":"Ambos jugadores eligen en privado. Las elecciones se revelan cuando ambos hayan elegido. La partida caduca tras 3 minutos.",
        "pt":"Ambos escolhem em privado. As escolhas são reveladas quando os dois tiverem escolhido. A partida expira após 3 minutos."
    },
    "game_ttt_instructions": {
        "en":"Take turns selecting a square. X goes first. The match expires after 5 minutes.",
        "ru":"По очереди выбирайте клетки. Первым ходит X. Игра завершится через 5 минут.",
        "de":"Wählt abwechselnd ein Feld. X beginnt. Das Spiel endet nach 5 Minuten.",
        "fr":"Choisissez une case à tour de rôle. X commence. La partie expire après 5 minutes.",
        "it":"Scegliete una casella a turno. Inizia X. La partita scade dopo 5 minuti.",
        "nl":"Kies om de beurt een vakje. X begint. De wedstrijd verloopt na 5 minuten.",
        "es":"Seleccionen casillas por turnos. X empieza. La partida caduca tras 5 minutos.",
        "pt":"Escolham casas alternadamente. X começa. A partida expira após 5 minutos."
    },
})


UI_TEXT.update({
    "game_winner": {
        "en":"🏆 {member} wins!","ru":"🏆 Победитель: {member}!","de":"🏆 {member} gewinnt!",
        "fr":"🏆 {member} gagne !","it":"🏆 Vince {member}!","nl":"🏆 {member} wint!",
        "es":"🏆 ¡{member} gana!","pt":"🏆 {member} venceu!"
    },
    "game_name_rps": {
        "en":"Rock, Paper, Scissors","ru":"Камень, ножницы, бумага","de":"Stein, Schere, Papier",
        "fr":"Pierre, feuille, ciseaux","it":"Sasso, carta, forbici","nl":"Steen, papier, schaar",
        "es":"Piedra, papel o tijera","pt":"Pedra, papel e tesoura"
    },
    "game_name_ttt": {
        "en":"Tic-Tac-Toe","ru":"Крестики-нолики","de":"Tic-Tac-Toe","fr":"Morpion",
        "it":"Tris","nl":"Boter-kaas-en-eieren","es":"Tres en raya","pt":"Jogo da velha"
    },
    "game_rps_title": {
        "en":"🪨 Rock, Paper, Scissors!","ru":"🪨 Камень, ножницы, бумага!",
        "de":"🪨 Stein, Schere, Papier!","fr":"🪨 Pierre, feuille, ciseaux !",
        "it":"🪨 Sasso, carta, forbici!","nl":"🪨 Steen, papier, schaar!",
        "es":"🪨 ¡Piedra, papel o tijera!","pt":"🪨 Pedra, papel e tesoura!"
    },
    "game_ttt_title": {
        "en":"❎ Tic-Tac-Toe","ru":"❎ Крестики-нолики","de":"❎ Tic-Tac-Toe",
        "fr":"❎ Morpion","it":"❎ Tris","nl":"❎ Boter-kaas-en-eieren",
        "es":"❎ Tres en raya","pt":"❎ Jogo da velha"
    },
    "game_ttt_new": {
        "en":"❎ Tic-Tac-Toe — New match","ru":"❎ Крестики-нолики — новая игра",
        "de":"❎ Tic-Tac-Toe — neues Spiel","fr":"❎ Morpion — nouvelle partie",
        "it":"❎ Tris — nuova partita","nl":"❎ Boter-kaas-en-eieren — nieuw spel",
        "es":"❎ Tres en raya — nueva partida","pt":"❎ Jogo da velha — nova partida"
    },
    "game_occupied_invite": {
        "en":"This invitation is for the selected player only.","ru":"Это приглашение предназначено только выбранному игроку.",
        "de":"Diese Einladung ist nur für den ausgewählten Spieler.","fr":"Cette invitation est réservée au joueur choisi.",
        "it":"Questo invito è riservato al giocatore selezionato.","nl":"Deze uitnodiging is alleen voor de geselecteerde speler.",
        "es":"Esta invitación es solo para el jugador seleccionado.","pt":"Este convite é apenas para o jogador selecionado."
    }
})


UI_TEXT.update({
    "achievement_first_catch":{"en":"🥇 First Catch — first gecko","ru":"🥇 Первая поимка — первый геккон","de":"🥇 Erster Fang — erster Gecko","fr":"🥇 Première capture — premier gecko","it":"🥇 Prima cattura — primo geco","nl":"🥇 Eerste vangst — eerste gekko","es":"🥇 Primera captura — primer gecko","pt":"🥇 Primeira captura — primeira lagartixa"},
    "achievement_collector_10":{"en":"📦 Collector — 10 catches","ru":"📦 Коллекционер — 10 поимок","de":"📦 Sammler — 10 Fänge","fr":"📦 Collectionneur — 10 captures","it":"📦 Collezionista — 10 catture","nl":"📦 Verzamelaar — 10 vangsten","es":"📦 Coleccionista — 10 capturas","pt":"📦 Colecionador — 10 capturas"},
    "achievement_hunter_50":{"en":"🏹 Gecko Hunter — 50 catches","ru":"🏹 Охотник на гекконов — 50 поимок","de":"🏹 Gecko-Jäger — 50 Fänge","fr":"🏹 Chasseur de geckos — 50 captures","it":"🏹 Cacciatore di gechi — 50 catture","nl":"🏹 Gecko-jager — 50 vangsten","es":"🏹 Cazador de geckos — 50 capturas","pt":"🏹 Caçador de lagartixas — 50 capturas"},
    "achievement_master_100":{"en":"👑 Gecko Master — 100 catches","ru":"👑 Мастер гекконов — 100 поимок","de":"👑 Gecko-Meister — 100 Fänge","fr":"👑 Maître des geckos — 100 captures","it":"👑 Maestro dei gechi — 100 catture","nl":"👑 Gecko-meester — 100 vangsten","es":"👑 Maestro de geckos — 100 capturas","pt":"👑 Mestre das lagartixas — 100 capturas"},
    "achievement_count_250":{"en":"🦎 Gecko Addict — 250 catches","ru":"🦎 Поклонник гекконов — 250 поимок","de":"🦎 Gecko-Fan — 250 Fänge","fr":"🦎 Passionné de geckos — 250 captures","it":"🦎 Appassionato di gechi — 250 catture","nl":"🦎 Gecko-fan — 250 vangsten","es":"🦎 Fan de geckos — 250 capturas","pt":"🦎 Fã de lagartixas — 250 capturas"},
    "achievement_count_500":{"en":"👑 Legendary Hunter — 500 catches","ru":"👑 Легендарный охотник — 500 поимок","de":"👑 Legendärer Jäger — 500 Fänge","fr":"👑 Chasseur légendaire — 500 captures","it":"👑 Cacciatore leggendario — 500 catture","nl":"👑 Legendarische jager — 500 vangsten","es":"👑 Cazador legendario — 500 capturas","pt":"👑 Caçador lendário — 500 capturas"},
    "achievement_count_1000":{"en":"💯 Gecko Legend — 1,000 catches","ru":"💯 Легенда гекконов — 1 000 поимок","de":"💯 Gecko-Legende — 1.000 Fänge","fr":"💯 Légende des geckos — 1 000 captures","it":"💯 Leggenda dei gechi — 1.000 catture","nl":"💯 Gecko-legende — 1.000 vangsten","es":"💯 Leyenda de los geckos — 1.000 capturas","pt":"💯 Lenda das lagartixas — 1.000 capturas"},
    "achievement_collection_5":{"en":"🧩 First Collection — 5 species","ru":"🧩 Первая коллекция — 5 видов","de":"🧩 Erste Sammlung — 5 Arten","fr":"🧩 Première collection — 5 espèces","it":"🧩 Prima collezione — 5 specie","nl":"🧩 Eerste verzameling — 5 soorten","es":"🧩 Primera colección — 5 especies","pt":"🧩 Primeira coleção — 5 espécies"},
    "achievement_collection_10":{"en":"🌿 Nature Lover — 10 species","ru":"🌿 Любитель природы — 10 видов","de":"🌿 Naturliebhaber — 10 Arten","fr":"🌿 Ami de la nature — 10 espèces","it":"🌿 Amante della natura — 10 specie","nl":"🌿 Natuurliefhebber — 10 soorten","es":"🌿 Amante de la naturaleza — 10 especies","pt":"🌿 Amante da natureza — 10 espécies"},
    "achievement_rare_collector":{"en":"💎 Rare Collector — 5 rare species","ru":"💎 Коллекционер редкостей — 5 редких видов","de":"💎 Sammler seltener Arten — 5 seltene Arten","fr":"💎 Collectionneur rare — 5 espèces rares","it":"💎 Collezionista raro — 5 specie rare","nl":"💎 Zeldzame verzamelaar — 5 zeldzame soorten","es":"💎 Coleccionista raro — 5 especies raras","pt":"💎 Colecionador raro — 5 espécies raras"},
    "achievement_epic_collector":{"en":"🔥 Epic Collector — 5 epic species","ru":"🔥 Эпический коллекционер — 5 эпических видов","de":"🔥 Epischer Sammler — 5 epische Arten","fr":"🔥 Collectionneur épique — 5 espèces épiques","it":"🔥 Collezionista epico — 5 specie epiche","nl":"🔥 Epische verzamelaar — 5 epische soorten","es":"🔥 Coleccionista épico — 5 especies épicas","pt":"🔥 Colecionador épico — 5 espécies épicas"},
    "achievement_legendary_collector":{"en":"🌟 Legendary Collector — 3 legendary species","ru":"🌟 Легендарный коллекционер — 3 легендарных вида","de":"🌟 Legendärer Sammler — 3 legendäre Arten","fr":"🌟 Collectionneur légendaire — 3 espèces légendaires","it":"🌟 Collezionista leggendario — 3 specie leggendarie","nl":"🌟 Legendarische verzamelaar — 3 legendarische soorten","es":"🌟 Coleccionista legendario — 3 especies legendarias","pt":"🌟 Colecionador lendário — 3 espécies lendárias"},
    "achievement_full_set":{"en":"🏆 Complete Collection — all species","ru":"🏆 Полная коллекция — все виды","de":"🏆 Vollständige Sammlung — alle Arten","fr":"🏆 Collection complète — toutes les espèces","it":"🏆 Collezione completa — tutte le specie","nl":"🏆 Complete verzameling — alle soorten","es":"🏆 Colección completa — todas las especies","pt":"🏆 Coleção completa — todas as espécies"},
    "achievement_perfect_collection":{"en":"🏅 Perfect Collection — every species caught 3 times","ru":"🏅 Идеальная коллекция — каждый вид пойман 3 раза","de":"🏅 Perfekte Sammlung — jede Art dreimal gefangen","fr":"🏅 Collection parfaite — chaque espèce capturée 3 fois","it":"🏅 Collezione perfetta — ogni specie catturata 3 volte","nl":"🏅 Perfecte verzameling — elke soort 3 keer gevangen","es":"🏅 Colección perfecta — cada especie atrapada 3 veces","pt":"🏅 Coleção perfeita — cada espécie capturada 3 vezes"},
    "achievement_santa_caught":{"en":"🎅 Christmas Miracle — caught Santa Gecko","ru":"🎅 Рождественское чудо — пойман геккон Санта","de":"🎅 Weihnachtswunder — Weihnachtsgecko gefangen","fr":"🎅 Miracle de Noël — gecko du Père Noël capturé","it":"🎅 Miracolo di Natale — catturato il geco Babbo Natale","nl":"🎅 Kerstwonder — Kerstgekko gevangen","es":"🎅 Milagro navideño — gecko Santa atrapado","pt":"🎅 Milagre de Natal — lagartixa Noel capturada"},
    "achievement_crazy_caught":{"en":"🤪 Unexpected Encounter — caught Crazy Gecko","ru":"🤪 Неожиданная встреча — пойман Безумный геккон","de":"🤪 Unerwartete Begegnung — Crazy Gecko gefangen","fr":"🤪 Rencontre inattendue — gecko fou capturé","it":"🤪 Incontro inaspettato — catturato il geco folle","nl":"🤪 Onverwachte ontmoeting — Crazy Gecko gevangen","es":"🤪 Encuentro inesperado — gecko loco atrapado","pt":"🤪 Encontro inesperado — lagartixa maluca capturada"},
    "achievement_lucky_discovered":{"en":"🍀 Lucky Day — caught Lucky Gecko","ru":"🍀 Удачный день — пойман Счастливый геккон","de":"🍀 Glückstag — Lucky Gecko gefangen","fr":"🍀 Jour de chance — gecko chanceux capturé","it":"🍀 Giorno fortunato — catturato il geco fortunato","nl":"🍀 Geluksdag — Lucky Gecko gevangen","es":"🍀 Día de suerte — gecko afortunado atrapado","pt":"🍀 Dia de sorte — lagartixa sortuda capturada"},
    "achievement_dragon_discovered":{"en":"🐉 Dragon Tamer — caught Dragon Gecko","ru":"🐉 Укротитель драконов — пойман Драконий геккон","de":"🐉 Drachenbezwinger — Drachengecko gefangen","fr":"🐉 Dompteur de dragons — gecko dragon capturé","it":"🐉 Domatore di draghi — catturato il geco drago","nl":"🐉 Drakentemmer — Draakgekko gevangen","es":"🐉 Domador de dragones — gecko dragón atrapado","pt":"🐉 Domador de dragões — lagartixa dragão capturada"},
    "achievement_ghost_discovered":{"en":"👻 Ghostbuster — caught Ghost Gecko","ru":"👻 Охотник за привидениями — пойман Призрачный геккон","de":"👻 Geisterjäger — Geistergecko gefangen","fr":"👻 Chasseur de fantômes — gecko fantôme capturé","it":"👻 Acchiappafantasmi — catturato il geco fantasma","nl":"👻 Spokenjager — Spookgekko gevangen","es":"👻 Cazafantasmas — gecko fantasma atrapado","pt":"👻 Caça-fantasmas — lagartixa fantasma capturada"},
    "achievement_vampire_discovered":{"en":"🧛 Night Stalker — caught Vampire Gecko","ru":"🧛 Ночной охотник — пойман Геккон-вампир","de":"🧛 Nachtjäger — Vampirgecko gefangen","fr":"🧛 Chasseur nocturne — gecko vampire capturé","it":"🧛 Predatore notturno — catturato il geco vampiro","nl":"🧛 Nachtjager — Vampiergekko gevangen","es":"🧛 Acechador nocturno — gecko vampiro atrapado","pt":"🧛 Caçador noturno — lagartixa vampira capturada"},
    "achievement_prehistoric_discovered":{"en":"🦖 Prehistoric Hunter — caught Prehistoric Gecko","ru":"🦖 Доисторический охотник — пойман Доисторический геккон","de":"🦖 Urzeitjäger — Urzeitgecko gefangen","fr":"🦖 Chasseur préhistorique — gecko préhistorique capturé","it":"🦖 Cacciatore preistorico — catturato il geco preistorico","nl":"🦖 Prehistorische jager — prehistorische gekko gevangen","es":"🦖 Cazador prehistórico — gecko prehistórico atrapado","pt":"🦖 Caçador pré-histórico — lagartixa pré-histórica capturada"},
    "achievement_gentleman_discovered":{"en":"🎩 Distinguished Hunter — caught Gentleman Gecko","ru":"🎩 Джентльмен-охотник — пойман Геккон-джентльмен","de":"🎩 Vornehmer Jäger — Gentleman-Gecko gefangen","fr":"🎩 Chasseur distingué — gecko gentleman capturé","it":"🎩 Cacciatore distinto — catturato il geco gentiluomo","nl":"🎩 Beschaafde jager — Gentleman-gekko gevangen","es":"🎩 Cazador distinguido — gecko caballero atrapado","pt":"🎩 Caçador distinto — lagartixa cavalheiro capturada"},
    "achievement_rainbow_discovered":{"en":"🌈 Rainbow Catcher — caught Rainbow Gecko","ru":"🌈 Радужный охотник — пойман Радужный геккон","de":"🌈 Regenbogenfänger — Regenbogengecko gefangen","fr":"🌈 Attrapeur d'arc-en-ciel — gecko arc-en-ciel capturé","it":"🌈 Cattura arcobaleno — catturato il geco arcobaleno","nl":"🌈 Regenboogvanger — regenbooggekko gevangen","es":"🌈 Cazador arcoíris — gecko arcoíris atrapado","pt":"🌈 Caçador do arco-íris — lagartixa arco-íris capturada"},
    "achievement_quick_catch":{"en":"⚡ Quick Catch — caught within the first minute","ru":"⚡ Быстрая поимка — пойман в первую минуту","de":"⚡ Schneller Fang — innerhalb der ersten Minute gefangen","fr":"⚡ Capture rapide — capturé dans la première minute","it":"⚡ Cattura rapida — catturato entro il primo minuto","nl":"⚡ Snelle vangst — binnen de eerste minuut gevangen","es":"⚡ Captura rápida — atrapado durante el primer minuto","pt":"⚡ Captura rápida — capturada no primeiro minuto"},
    "achievement_night_hunter":{"en":"🌙 Night Hunter — caught between 22:00 and 05:00 Moscow time","ru":"🌙 Ночной охотник — поимка с 22:00 до 05:00 по Москве","de":"🌙 Nachtjäger — Fang zwischen 22:00 und 05:00 Moskauer Zeit","fr":"🌙 Chasseur nocturne — capture entre 22 h et 5 h, heure de Moscou","it":"🌙 Cacciatore notturno — cattura tra le 22:00 e le 05:00, ora di Mosca","nl":"🌙 Nachtjager — gevangen tussen 22:00 en 05:00 Moskouse tijd","es":"🌙 Cazador nocturno — captura entre las 22:00 y las 05:00, hora de Moscú","pt":"🌙 Caçador noturno — captura entre 22:00 e 05:00, horário de Moscou"},
    "achievement_early_bird":{"en":"🌅 Early Bird — caught between 05:00 and 09:00 Moscow time","ru":"🌅 Ранняя пташка — поимка с 05:00 до 09:00 по Москве","de":"🌅 Frühaufsteher — Fang zwischen 05:00 und 09:00 Moskauer Zeit","fr":"🌅 Lève-tôt — capture entre 5 h et 9 h, heure de Moscou","it":"🌅 Mattiniero — cattura tra le 05:00 e le 09:00, ora di Mosca","nl":"🌅 Vroege vogel — gevangen tussen 05:00 en 09:00 Moskouse tijd","es":"🌅 Madrugador — captura entre las 05:00 y las 09:00, hora de Moscú","pt":"🌅 Madrugador — captura entre 05:00 e 09:00, horário de Moscou"},
    "achievement_dedicated_7_days":{"en":"📅 Dedicated Hunter — 7 days in a row","ru":"📅 Преданный охотник — 7 дней подряд","de":"📅 Engagierter Jäger — 7 Tage in Folge","fr":"📅 Chasseur assidu — 7 jours d'affilée","it":"📅 Cacciatore assiduo — 7 giorni di fila","nl":"📅 Toegewijde jager — 7 dagen op rij","es":"📅 Cazador dedicado — 7 días seguidos","pt":"📅 Caçador dedicado — 7 dias seguidos"},
    "achievement_veteran_30_days":{"en":"🗓️ Veteran — 30 different days","ru":"🗓️ Ветеран — 30 разных дней охоты","de":"🗓️ Veteran — an 30 verschiedenen Tagen","fr":"🗓️ Vétéran — 30 jours différents","it":"🗓️ Veterano — 30 giorni diversi","nl":"🗓️ Veteraan — 30 verschillende dagen","es":"🗓️ Veterano — 30 días diferentes","pt":"🗓️ Veterano — 30 dias diferentes"},
    "achievement_mystery_hunter":{"en":"🕵️ Mystery Hunter — 5 rare geckos","ru":"🕵️ Таинственный охотник — 5 редких гекконов","de":"🕵️ Geheimnisjäger — 5 seltene Geckos","fr":"🕵️ Chasseur mystérieux — 5 geckos rares","it":"🕵️ Cacciatore misterioso — 5 gechi rari","nl":"🕵️ Mysterie-jager — 5 zeldzame gekko's","es":"🕵️ Cazador misterioso — 5 geckos raros","pt":"🕵️ Caçador misterioso — 5 lagartixas raras"},
    "achievement_super_lucky":{"en":"🍀 Super Lucky — 5 Lucky Geckos","ru":"🍀 Суперудача — 5 Счастливых гекконов","de":"🍀 Superglück — 5 Lucky Geckos","fr":"🍀 Super chance — 5 geckos chanceux","it":"🍀 Super fortuna — 5 gechi fortunati","nl":"🍀 Supergeluk — 5 Lucky Gecko's","es":"🍀 Súper suerte — 5 geckos afortunados","pt":"🍀 Super sorte — 5 lagartixas sortudas"},
    "achievement_dragon_master":{"en":"🐲 Dragon Master — 10 Dragon Geckos","ru":"🐲 Повелитель драконов — 10 Драконьих гекконов","de":"🐲 Drachenmeister — 10 Drachengeckos","fr":"🐲 Maître des dragons — 10 geckos dragons","it":"🐲 Maestro dei draghi — 10 gechi drago","nl":"🐲 Drakenmeester — 10 Draakgekko's","es":"🐲 Maestro de dragones — 10 geckos dragón","pt":"🐲 Mestre dos dragões — 10 lagartixas dragão"}
})


COMMAND_DESCRIPTIONS = {
    "Open the Catnip shop, gecko collection and achievements": {
        "ru":"Открыть магазин Catnip, коллекцию гекконов и достижения","de":"Catnip-Shop, Gecko-Sammlung und Erfolge öffnen",
        "fr":"Ouvrir la boutique Catnip, la collection de geckos et les succès","it":"Apri il negozio Catnip, la collezione di gechi e gli obiettivi",
        "nl":"De Catnip-winkel, geckoverzameling en prestaties openen","es":"Abrir la tienda Catnip, la colección de geckos y los logros",
        "pt":"Abrir a loja Catnip, a coleção de lagartixas e as conquistas"
    },
    "Check your daily Catnip tasks and progress": {
        "ru":"Проверить ежедневные задания Catnip и прогресс","de":"Tägliche Catnip-Aufgaben und Fortschritt ansehen",
        "fr":"Voir les tâches Catnip quotidiennes et la progression","it":"Controlla le attività Catnip giornaliere e i progressi",
        "nl":"Je dagelijkse Catnip-taken en voortgang bekijken","es":"Consultar las tareas diarias de Catnip y el progreso",
        "pt":"Verificar as tarefas diárias de Catnip e o progresso"
    },
    "Check your Catnip balance": {
        "ru":"Проверить баланс кошачьей мяты","de":"Dein Catnip-Guthaben ansehen","fr":"Consulter ton solde Catnip",
        "it":"Controlla il tuo saldo Catnip","nl":"Je Catnip-saldo bekijken","es":"Consultar tu saldo de Catnip",
        "pt":"Verificar seu saldo de Catnip"
    },
    "Show your latest Catnip activity": {
        "ru":"Показать последние операции с кошачьей мятой","de":"Deine letzten Catnip-Aktivitäten anzeigen",
        "fr":"Afficher tes dernières activités Catnip","it":"Mostra le tue ultime attività Catnip",
        "nl":"Je recente Catnip-activiteiten tonen","es":"Mostrar tu actividad reciente de Catnip",
        "pt":"Mostrar suas atividades recentes de Catnip"
    },
    "View your personal Gecko collection and achievements": {
        "ru":"Посмотреть личную коллекцию гекконов и достижения","de":"Deine Gecko-Sammlung und Erfolge ansehen",
        "fr":"Voir ta collection personnelle de geckos et tes succès","it":"Visualizza la tua collezione personale di gechi e gli obiettivi",
        "nl":"Je persoonlijke geckoverzameling en prestaties bekijken","es":"Ver tu colección personal de geckos y tus logros",
        "pt":"Ver sua coleção pessoal de lagartixas e conquistas"
    },
    "Give additional geckos to a member (bot owner only)": {
        "ru":"Выдать участнику дополнительных гекконов (только владелец бота)","de":"Einem Mitglied zusätzliche Geckos geben (nur Bot-Eigentümer)",
        "fr":"Donner des geckos supplémentaires à un membre (propriétaire du bot uniquement)",
        "it":"Assegna gechi aggiuntivi a un membro (solo proprietario del bot)",
        "nl":"Extra gekko's aan een lid geven (alleen boteigenaar)","es":"Dar geckos adicionales a un miembro (solo propietario del bot)",
        "pt":"Dar lagartixas adicionais a um membro (apenas proprietário do bot)"
    },
    "Show the top 10 Gecko collectors on this server": {
        "ru":"Показать топ-10 коллекционеров гекконов на сервере","de":"Die Top 10 der Gecko-Sammler auf diesem Server anzeigen",
        "fr":"Afficher les 10 meilleurs collectionneurs de geckos du serveur","it":"Mostra i 10 migliori collezionisti di gechi del server",
        "nl":"De top 10 geckoverzamelaars op deze server tonen","es":"Mostrar los 10 mejores coleccionistas de geckos del servidor",
        "pt":"Mostrar os 10 maiores colecionadores de lagartixas do servidor"
    },
    "Show the top 10 Catnip earners on this server": {
        "ru":"Показать топ-10 участников по заработанной кошачьей мяте","de":"Die Top 10 der Catnip-Verdiener auf diesem Server anzeigen",
        "fr":"Afficher les 10 meilleurs gagneurs de Catnip du serveur","it":"Mostra i 10 utenti che hanno ottenuto più Catnip nel server",
        "nl":"De top 10 Catnip-verdieners op deze server tonen","es":"Mostrar los 10 usuarios que más Catnip han ganado en el servidor",
        "pt":"Mostrar os 10 usuários que mais ganharam Catnip no servidor"
    },
    "Challenge a member to Tic-Tac-Toe": {
        "ru":"Вызвать участника на игру в крестики-нолики","de":"Ein Mitglied zu Tic-Tac-Toe herausfordern",
        "fr":"Défier un membre au morpion","it":"Sfida un membro a tris","nl":"Een lid uitdagen voor boter-kaas-en-eieren",
        "es":"Desafiar a un miembro al tres en raya","pt":"Desafiar um membro para jogar da velha"
    },
    "Challenge another member to Rock, Paper, Scissors": {
        "ru":"Вызвать участника на игру «Камень, ножницы, бумага»","de":"Ein anderes Mitglied zu Stein, Schere, Papier herausfordern",
        "fr":"Défier un membre à pierre, feuille, ciseaux","it":"Sfida un membro a sasso, carta, forbici",
        "nl":"Een ander lid uitdagen voor steen, papier, schaar","es":"Desafiar a otro miembro a piedra, papel o tijera",
        "pt":"Desafiar outro membro para pedra, papel e tesoura"
    },
    "Start a Gecko Hunt immediately (bot owner only)": {
        "ru":"Немедленно начать охоту на геккона (только владелец бота)","de":"Eine Gecko-Jagd sofort starten (nur Bot-Eigentümer)",
        "fr":"Démarrer immédiatement une chasse au gecko (propriétaire du bot uniquement)",
        "it":"Avvia subito una caccia al geco (solo proprietario del bot)",
        "nl":"Meteen een gekkojacht starten (alleen boteigenaar)","es":"Iniciar una caza de geckos inmediatamente (solo propietario del bot)",
        "pt":"Iniciar uma caça às lagartixas imediatamente (apenas proprietário do bot)"
    }
}


def translate_command_description(message: str, locale) -> str | None:
    value = getattr(locale, "value", locale)
    if not value:
        return None
    language = re.split(r"[-_]", str(value).lower(), maxsplit=1)[0]
    if language not in SUPPORTED_UI_LANGUAGES:
        return None
    return COMMAND_DESCRIPTIONS.get(message, {}).get(language)


UI_TEXT.update({
    "rock":{"en":"Rock","ru":"Камень","de":"Stein","fr":"Pierre","it":"Sasso","nl":"Steen","es":"Piedra","pt":"Pedra"},
    "paper":{"en":"Paper","ru":"Бумага","de":"Papier","fr":"Feuille","it":"Carta","nl":"Papier","es":"Papel","pt":"Papel"},
    "scissors":{"en":"Scissors","ru":"Ножницы","de":"Schere","fr":"Ciseaux","it":"Forbici","nl":"Schaar","es":"Tijeras","pt":"Tesoura"}
})


UI_TEXT.update({
    "catnip_center_title":{"en":"🪴 Catnip Center","ru":"🪴 Центр Catnip","de":"🪴 Catnip-Zentrale","fr":"🪴 Centre Catnip","it":"🪴 Centro Catnip","nl":"🪴 Catnipcentrum","es":"🪴 Centro Catnip","pt":"🪴 Centro Catnip"},
    "catnip_shop_title":{"en":"🛍️ Catnip Shop","ru":"🛍️ Магазин Catnip","de":"🛍️ Catnip-Shop","fr":"🛍️ Boutique Catnip","it":"🛍️ Negozio Catnip","nl":"🛍️ Catnip-winkel","es":"🛍️ Tienda Catnip","pt":"🛍️ Loja Catnip"},
    "achievement_panel_title":{"en":"🏆 Achievements","ru":"🏆 Достижения","de":"🏆 Erfolge","fr":"🏆 Succès","it":"🏆 Obiettivi","nl":"🏆 Prestaties","es":"🏆 Logros","pt":"🏆 Conquistas"}
})


COMMAND_DESCRIPTIONS.update({
    "Disable the PolyLizard AI assistant (admins)": {
        "ru":"Отключить ИИ-помощника PolyLizard (для администраторов)","de":"PolyLizard-KI-Assistent deaktivieren (Admins)",
        "fr":"Désactiver l'assistant IA PolyLizard (administrateurs)","it":"Disattiva l'assistente IA PolyLizard (amministratori)",
        "nl":"De PolyLizard AI-assistent uitschakelen (beheerders)","es":"Desactivar el asistente de IA PolyLizard (administradores)",
        "pt":"Desativar o assistente de IA PolyLizard (administradores)"
    },
    "Generate a video using the connected ComfyUI service": {
        "ru":"Создать видео через подключённый сервис ComfyUI","de":"Ein Video mit dem verbundenen ComfyUI-Dienst erstellen",
        "fr":"Générer une vidéo avec le service ComfyUI connecté","it":"Genera un video usando il servizio ComfyUI collegato",
        "nl":"Een video maken met de verbonden ComfyUI-service","es":"Crear un vídeo con el servicio ComfyUI conectado",
        "pt":"Gerar um vídeo usando o serviço ComfyUI conectado"
    },
    "Clear saved translations only (administrators)": {
        "ru":"Очистить только сохранённые переводы (для администраторов)","de":"Nur gespeicherte Übersetzungen löschen (Administratoren)",
        "fr":"Effacer uniquement les traductions enregistrées (administrateurs)","it":"Cancella solo le traduzioni salvate (amministratori)",
        "nl":"Alleen opgeslagen vertalingen wissen (beheerders)","es":"Borrar solo las traducciones guardadas (administradores)",
        "pt":"Limpar apenas as traduções salvas (administradores)"
    },
    "Enable the daily morning greeting (admins only)": {
        "ru":"Включить ежедневное утреннее приветствие (только администраторы)","de":"Täglichen Morgengruß aktivieren (nur Admins)",
        "fr":"Activer le message de bienvenue matinal quotidien (admins uniquement)","it":"Attiva il saluto mattutino quotidiano (solo amministratori)",
        "nl":"De dagelijkse ochtendgroet inschakelen (alleen beheerders)","es":"Activar el saludo matutino diario (solo administradores)",
        "pt":"Ativar a saudação matinal diária (somente administradores)"
    },
    "Disable the daily morning greeting (admins only)": {
        "ru":"Отключить ежедневное утреннее приветствие (только администраторы)","de":"Täglichen Morgengruß deaktivieren (nur Admins)",
        "fr":"Désactiver le message de bienvenue matinal quotidien (admins uniquement)","it":"Disattiva il saluto mattutino quotidiano (solo amministratori)",
        "nl":"De dagelijkse ochtendgroet uitschakelen (alleen beheerders)","es":"Desactivar el saludo matutino diario (solo administradores)",
        "pt":"Desativar a saudação matinal diária (somente administradores)"
    },
    "Show morning greeting settings (admins only)": {
        "ru":"Показать настройки утреннего приветствия (только администраторы)","de":"Einstellungen des Morgengrußes anzeigen (nur Admins)",
        "fr":"Afficher les paramètres du message matinal (admins uniquement)","it":"Mostra le impostazioni del saluto mattutino (solo amministratori)",
        "nl":"Instellingen voor de ochtendgroet tonen (alleen beheerders)","es":"Mostrar la configuración del saludo matutino (solo administradores)",
        "pt":"Mostrar as configurações da saudação matinal (somente administradores)"
    },
    "Publish a message as the bot (application owner only)": {
        "ru":"Опубликовать сообщение от имени бота (только владелец приложения)","de":"Eine Nachricht als Bot veröffentlichen (nur App-Eigentümer)",
        "fr":"Publier un message en tant que bot (propriétaire de l'application uniquement)","it":"Pubblica un messaggio come bot (solo proprietario dell'applicazione)",
        "nl":"Een bericht als bot plaatsen (alleen eigenaar van de applicatie)","es":"Publicar un mensaje como bot (solo propietario de la aplicación)",
        "pt":"Publicar uma mensagem como bot (apenas proprietário do aplicativo)"
    },
    "Show all servers where PolyLizard is installed (bot owner only)": {
        "ru":"Показать все серверы, на которых установлен PolyLizard (только владелец бота)","de":"Alle Server anzeigen, auf denen PolyLizard installiert ist (nur Bot-Eigentümer)",
        "fr":"Afficher tous les serveurs où PolyLizard est installé (propriétaire du bot uniquement)","it":"Mostra tutti i server in cui PolyLizard è installato (solo proprietario del bot)",
        "nl":"Alle servers tonen waarop PolyLizard is geïnstalleerd (alleen boteigenaar)","es":"Mostrar todos los servidores donde está instalado PolyLizard (solo propietario del bot)",
        "pt":"Mostrar todos os servidores onde o PolyLizard está instalado (apenas proprietário do bot)"
    },
    "Add a server-specific translation term (admins only)": {
        "ru":"Добавить особый термин перевода для сервера (только администраторы)","de":"Einen serverspezifischen Übersetzungsbegriff hinzufügen (nur Admins)",
        "fr":"Ajouter un terme de traduction propre au serveur (admins uniquement)","it":"Aggiungi un termine di traduzione specifico del server (solo amministratori)",
        "nl":"Een serverspecifieke vertaalterm toevoegen (alleen beheerders)","es":"Añadir un término de traducción específico del servidor (solo administradores)",
        "pt":"Adicionar um termo de tradução específico do servidor (somente administradores)"
    },
    "Remove a server-specific translation term (admins only)": {
        "ru":"Удалить особый термин перевода для сервера (только администраторы)","de":"Einen serverspezifischen Übersetzungsbegriff entfernen (nur Admins)",
        "fr":"Supprimer un terme de traduction propre au serveur (admins uniquement)","it":"Rimuovi un termine di traduzione specifico del server (solo amministratori)",
        "nl":"Een serverspecifieke vertaalterm verwijderen (alleen beheerders)","es":"Eliminar un término de traducción específico del servidor (solo administradores)",
        "pt":"Remover um termo de tradução específico do servidor (somente administradores)"
    },
    "Show this server's special translation terms (admins only)": {
        "ru":"Показать особые термины перевода этого сервера (только администраторы)","de":"Spezielle Übersetzungsbegriffe dieses Servers anzeigen (nur Admins)",
        "fr":"Afficher les termes de traduction spéciaux du serveur (admins uniquement)","it":"Mostra i termini di traduzione speciali del server (solo amministratori)",
        "nl":"Speciale vertaaltermen van deze server tonen (alleen beheerders)","es":"Mostrar los términos de traducción especiales del servidor (solo administradores)",
        "pt":"Mostrar os termos de tradução especiais do servidor (somente administradores)"
    },
    "Enable a translation language for the whole server (admins only)": {
        "ru":"Включить язык перевода для всего сервера (только администраторы)","de":"Eine Übersetzungssprache für den gesamten Server aktivieren (nur Admins)",
        "fr":"Activer une langue de traduction pour tout le serveur (admins uniquement)","it":"Attiva una lingua di traduzione per l'intero server (solo amministratori)",
        "nl":"Een vertaaltaal inschakelen voor de hele server (alleen beheerders)","es":"Activar un idioma de traducción para todo el servidor (solo administradores)",
        "pt":"Ativar um idioma de tradução para todo o servidor (somente administradores)"
    },
    "Disable a translation language for the whole server (admins only)": {
        "ru":"Отключить язык перевода для всего сервера (только администраторы)","de":"Eine Übersetzungssprache für den gesamten Server deaktivieren (nur Admins)",
        "fr":"Désactiver une langue de traduction pour tout le serveur (admins uniquement)","it":"Disattiva una lingua di traduzione per l'intero server (solo amministratori)",
        "nl":"Een vertaaltaal uitschakelen voor de hele server (alleen beheerders)","es":"Desactivar un idioma de traducción para todo el servidor (solo administradores)",
        "pt":"Desativar um idioma de tradução para todo o servidor (somente administradores)"
    },
    "Show enabled translation languages for this server (admins only)": {
        "ru":"Показать включённые языки перевода на сервере (только администраторы)","de":"Aktivierte Übersetzungssprachen für diesen Server anzeigen (nur Admins)",
        "fr":"Afficher les langues de traduction activées sur ce serveur (admins uniquement)","it":"Mostra le lingue di traduzione abilitate per questo server (solo amministratori)",
        "nl":"Ingeschakelde vertaaltalen voor deze server tonen (alleen beheerders)","es":"Mostrar los idiomas de traducción activados en este servidor (solo administradores)",
        "pt":"Mostrar os idiomas de tradução ativados neste servidor (somente administradores)"
    },
    "Enable translations in a server channel (admins only)": {
        "ru":"Включить переводы в канале сервера (только администраторы)","de":"Übersetzungen in einem Serverkanal aktivieren (nur Admins)",
        "fr":"Activer les traductions dans un salon du serveur (admins uniquement)","it":"Attiva le traduzioni in un canale del server (solo amministratori)",
        "nl":"Vertalingen inschakelen in een serverkanaal (alleen beheerders)","es":"Activar traducciones en un canal del servidor (solo administradores)",
        "pt":"Ativar traduções em um canal do servidor (somente administradores)"
    },
    "Disable translations in a server channel (admins only)": {
        "ru":"Отключить переводы в канале сервера (только администраторы)","de":"Übersetzungen in einem Serverkanal deaktivieren (nur Admins)",
        "fr":"Désactiver les traductions dans un salon du serveur (admins uniquement)","it":"Disattiva le traduzioni in un canale del server (solo amministratori)",
        "nl":"Vertalingen uitschakelen in een serverkanaal (alleen beheerders)","es":"Desactivar traducciones en un canal del servidor (solo administradores)",
        "pt":"Desativar traduções em um canal do servidor (somente administradores)"
    },
    "List channels where translations are enabled (admins only)": {
        "ru":"Показать каналы, в которых включены переводы (только администраторы)","de":"Kanäle mit aktivierten Übersetzungen auflisten (nur Admins)",
        "fr":"Lister les salons où les traductions sont activées (admins uniquement)","it":"Elenca i canali in cui le traduzioni sono abilitate (solo amministratori)",
        "nl":"Kanalen met ingeschakelde vertalingen weergeven (alleen beheerders)","es":"Listar los canales donde están activadas las traducciones (solo administradores)",
        "pt":"Listar os canais onde as traduções estão ativadas (somente administradores)"
    },
    "Set the multilingual welcome message (admins only)": {
        "ru":"Настроить многоязычное приветственное сообщение (только администраторы)","de":"Mehrsprachige Willkommensnachricht festlegen (nur Admins)",
        "fr":"Définir le message de bienvenue multilingue (admins uniquement)","it":"Imposta il messaggio di benvenuto multilingue (solo amministratori)",
        "nl":"Het meertalige welkomstbericht instellen (alleen beheerders)","es":"Configurar el mensaje de bienvenida multilingüe (solo administradores)",
        "pt":"Definir a mensagem de boas-vindas multilíngue (somente administradores)"
    },
    "Restore the default multilingual welcome message (admins only)": {
        "ru":"Восстановить стандартное многоязычное приветствие (только администраторы)","de":"Mehrsprachige Standard-Willkommensnachricht wiederherstellen (nur Admins)",
        "fr":"Restaurer le message de bienvenue multilingue par défaut (admins uniquement)","it":"Ripristina il messaggio di benvenuto multilingue predefinito (solo amministratori)",
        "nl":"Het standaard meertalige welkomstbericht herstellen (alleen beheerders)","es":"Restaurar el mensaje de bienvenida multilingüe predeterminado (solo administradores)",
        "pt":"Restaurar a mensagem de boas-vindas multilíngue padrão (somente administradores)"
    },
    "Show the current welcome message settings (admins only)": {
        "ru":"Показать текущие настройки приветственного сообщения (только администраторы)","de":"Aktuelle Einstellungen der Willkommensnachricht anzeigen (nur Admins)",
        "fr":"Afficher les paramètres actuels du message de bienvenue (admins uniquement)","it":"Mostra le impostazioni attuali del messaggio di benvenuto (solo amministratori)",
        "nl":"De huidige instellingen van het welkomstbericht tonen (alleen beheerders)","es":"Mostrar la configuración actual del mensaje de bienvenida (solo administradores)",
        "pt":"Mostrar as configurações atuais da mensagem de boas-vindas (somente administradores)"
    }
})


COMMAND_DESCRIPTIONS.update({
    "View another member's collection": {
        "ru":"Посмотреть коллекцию другого участника","de":"Die Sammlung eines anderen Mitglieds ansehen",
        "fr":"Voir la collection d'un autre membre","it":"Visualizza la collezione di un altro membro",
        "nl":"De verzameling van een ander lid bekijken","es":"Ver la colección de otro miembro",
        "pt":"Ver a coleção de outro membro"
    },
    "Member who will receive the geckos": {
        "ru":"Участник, который получит гекконов","de":"Mitglied, das die Geckos erhält",
        "fr":"Membre qui recevra les geckos","it":"Membro che riceverà i gechi",
        "nl":"Lid dat de gekko's ontvangt","es":"Miembro que recibirá los geckos",
        "pt":"Membro que receberá as lagartixas"
    },
    "Gecko species": {
        "ru":"Вид геккона","de":"Gecko-Art","fr":"Espèce de gecko","it":"Specie di geco",
        "nl":"Geckosoort","es":"Especie de gecko","pt":"Espécie de lagartixa"
    },
    "Number of geckos to create": {
        "ru":"Количество гекконов для выдачи","de":"Anzahl der zu erstellenden Geckos",
        "fr":"Nombre de geckos à créer","it":"Numero di gechi da creare",
        "nl":"Aantal gekko's om aan te maken","es":"Número de geckos que se crearán",
        "pt":"Número de lagartixas a criar"
    },
    "The member you want to challenge": {
        "ru":"Участник, которого ты хочешь вызвать","de":"Das Mitglied, das du herausfordern möchtest",
        "fr":"Le membre que tu souhaites défier","it":"Il membro che vuoi sfidare",
        "nl":"Het lid dat je wilt uitdagen","es":"El miembro al que quieres desafiar",
        "pt":"O membro que você deseja desafiar"
    },
    "Welcome text (up to 6000 characters); placeholders: {user}, {count}": {
        "ru":"Текст приветствия (до 6000 символов); переменные: {user}, {count}",
        "de":"Willkommenstext (bis zu 6000 Zeichen); Platzhalter: {user}, {count}",
        "fr":"Texte de bienvenue (jusqu'à 6000 caractères) ; variables : {user}, {count}",
        "it":"Testo di benvenuto (fino a 6000 caratteri); segnaposto: {user}, {count}",
        "nl":"Welkomsttekst (maximaal 6000 tekens); placeholders: {user}, {count}",
        "es":"Texto de bienvenida (hasta 6000 caracteres); marcadores: {user}, {count}",
        "pt":"Texto de boas-vindas (até 6000 caracteres); marcadores: {user}, {count}"
    },
    "Language of the original text; leave empty for auto-detection": {
        "ru":"Язык исходного текста; оставь пустым для автоопределения",
        "de":"Sprache des Originaltexts; leer lassen für automatische Erkennung",
        "fr":"Langue du texte original ; laisser vide pour la détection automatique",
        "it":"Lingua del testo originale; lascia vuoto per il rilevamento automatico",
        "nl":"Taal van de oorspronkelijke tekst; leeg laten voor automatische detectie",
        "es":"Idioma del texto original; dejar vacío para detección automática",
        "pt":"Idioma do texto original; deixe vazio para detecção automática"
    }
})


UI_TEXT.update({
    "game_ttt_wrong_channel":{"en":"Please play Tic-Tac-Toe in #tic-tac-toe.","ru":"Играй в крестики-нолики в канале #tic-tac-toe.","de":"Bitte spiele Tic-Tac-Toe in #tic-tac-toe.","fr":"Joue au morpion dans #tic-tac-toe.","it":"Gioca a tris in #tic-tac-toe.","nl":"Speel boter-kaas-en-eieren in #tic-tac-toe.","es":"Juega al tres en raya en #tic-tac-toe.","pt":"Jogue da velha em #tic-tac-toe."},
    "game_rps_wrong_channel":{"en":"Please play Rock, Paper, Scissors in #rock-paper-scissors.","ru":"Играй в «Камень, ножницы, бумага» в канале #rock-paper-scissors.","de":"Bitte spiele Stein, Schere, Papier in #rock-paper-scissors.","fr":"Joue à pierre, feuille, ciseaux dans #rock-paper-scissors.","it":"Gioca a sasso, carta, forbici in #rock-paper-scissors.","nl":"Speel steen, papier, schaar in #rock-paper-scissors.","es":"Juega a piedra, papel o tijera en #rock-paper-scissors.","pt":"Jogue pedra, papel e tesoura em #rock-paper-scissors."},
    "game_challenge_header":{"en":"{challenger} challenged {opponent}!","ru":"{challenger} вызывает {opponent} на игру!","de":"{challenger} hat {opponent} herausgefordert!","fr":"{challenger} a défié {opponent} !","it":"{challenger} ha sfidato {opponent}!","nl":"{challenger} daagt {opponent} uit!","es":"¡{challenger} ha desafiado a {opponent}!","pt":"{challenger} desafiou {opponent}!"},
    "gecko_hunt_already_active":{"en":"🦎 A Gecko Hunt is already active. Let this round finish first.","ru":"🦎 Охота на геккона уже идёт. Сначала дождись завершения раунда.","de":"🦎 Eine Gecko-Jagd läuft bereits. Warte erst das Ende dieser Runde ab.","fr":"🦎 Une chasse au gecko est déjà en cours. Attends la fin de cette manche.","it":"🦎 Una caccia al geco è già attiva. Attendi prima la fine del round.","nl":"🦎 Er is al een gekkojacht bezig. Wacht eerst tot deze ronde is afgelopen.","es":"🦎 Ya hay una caza de geckos activa. Espera a que termine esta ronda.","pt":"🦎 Já existe uma caça às lagartixas ativa. Aguarde o fim desta rodada."},
    "gecko_hunt_started":{"en":"🦎 Gecko Hunt started!","ru":"🦎 Охота на геккона началась!","de":"🦎 Gecko-Jagd gestartet!","fr":"🦎 La chasse au gecko a commencé !","it":"🦎 Caccia al geco avviata!","nl":"🦎 De gekkojacht is gestart!","es":"🦎 ¡La caza de geckos ha comenzado!","pt":"🦎 A caça às lagartixas começou!"}
})


UI_TEXT.update({
    "gecko_hunt_start_success":{"en":"✅ Gecko Hunt started! The announcement has been sent.","ru":"✅ Охота на геккона запущена! Объявление опубликовано.","de":"✅ Gecko-Jagd gestartet! Die Ankündigung wurde veröffentlicht.","fr":"✅ Chasse au gecko lancée ! L'annonce a été publiée.","it":"✅ Caccia al geco avviata! L'annuncio è stato pubblicato.","nl":"✅ Gekkojacht gestart! De aankondiging is geplaatst.","es":"✅ ¡Caza de geckos iniciada! El anuncio se ha publicado.","pt":"✅ Caça às lagartixas iniciada! O anúncio foi publicado."},
    "gecko_hunt_start_permission_error":{"en":"Could not start Gecko Hunt. Check the bot's permissions in #gecko-hunt.","ru":"Не удалось начать охоту. Проверь права бота в канале #gecko-hunt.","de":"Gecko-Jagd konnte nicht gestartet werden. Prüfe die Bot-Berechtigungen in #gecko-hunt.","fr":"Impossible de lancer la chasse. Vérifie les permissions du bot dans #gecko-hunt.","it":"Impossibile avviare la caccia. Controlla i permessi del bot in #gecko-hunt.","nl":"De gekkojacht kon niet starten. Controleer de botrechten in #gecko-hunt.","es":"No se pudo iniciar la caza. Comprueba los permisos del bot en #gecko-hunt.","pt":"Não foi possível iniciar a caça. Verifique as permissões do bot em #gecko-hunt."},
    "gecko_hunt_start_config_error":{"en":"Could not start Gecko Hunt. The game channel may not be configured.","ru":"Не удалось начать охоту. Возможно, игровой канал не настроен.","de":"Gecko-Jagd konnte nicht gestartet werden. Der Spielkanal ist möglicherweise nicht eingerichtet.","fr":"Impossible de lancer la chasse. Le salon de jeu n'est peut-être pas configuré.","it":"Impossibile avviare la caccia. Il canale di gioco potrebbe non essere configurato.","nl":"De gekkojacht kon niet starten. Het gamekanaal is mogelijk niet ingesteld.","es":"No se pudo iniciar la caza. Es posible que el canal del juego no esté configurado.","pt":"Não foi possível iniciar a caça. O canal do jogo pode não estar configurado."}
})


UI_TEXT.update({
    "ai_enabled": {"en": "PolyLizard AI is enabled on this server.", "ru": "ИИ-помощник PolyLizard включён на этом сервере.", "de": "PolyLizard AI ist auf diesem Server aktiviert.", "fr": "L’assistant IA PolyLizard est activé sur ce serveur.", "it": "L’assistente IA PolyLizard è attivato su questo server.", "nl": "PolyLizard AI is ingeschakeld op deze server.", "es": "PolyLizard AI está activado en este servidor.", "pt": "O assistente de IA PolyLizard está ativado neste servidor."},
    "ai_disabled": {"en": "PolyLizard AI is disabled on this server.", "ru": "ИИ-помощник PolyLizard отключён на этом сервере.", "de": "PolyLizard AI ist auf diesem Server deaktiviert.", "fr": "L’assistant IA PolyLizard est désactivé sur ce serveur.", "it": "L’assistente IA PolyLizard è disattivato su questo server.", "nl": "PolyLizard AI is uitgeschakeld op deze server.", "es": "PolyLizard AI está desactivado en este servidor.", "pt": "O assistente de IA PolyLizard está desativado neste servidor."},
    "ai_features_disabled": {"en": "AI features are disabled by this server’s administrators.", "ru": "ИИ-функции отключены администраторами этого сервера.", "de": "KI-Funktionen wurden von den Serveradministratoren deaktiviert.", "fr": "Les fonctions IA sont désactivées par les administrateurs du serveur.", "it": "Le funzioni IA sono disattivate dagli amministratori del server.", "nl": "AI-functies zijn uitgeschakeld door de serverbeheerders.", "es": "Las funciones de IA están desactivadas por los administradores del servidor.", "pt": "Os recursos de IA foram desativados pelos administradores do servidor."},
    "service_starting": {"en": "The service is still starting. Please try again shortly.", "ru": "Сервис ещё запускается. Попробуй немного позже.", "de": "Der Dienst wird noch gestartet. Bitte versuche es gleich erneut.", "fr": "Le service démarre encore. Réessaie dans un instant.", "it": "Il servizio è ancora in avvio. Riprova tra poco.", "nl": "De service wordt nog gestart. Probeer het zo opnieuw.", "es": "El servicio aún se está iniciando. Inténtalo de nuevo en breve.", "pt": "O serviço ainda está iniciando. Tente novamente em instantes."},
    "video_created": {"en": "🎬 Done! Your video has been created.", "ru": "🎬 Готово! Видео создано.", "de": "🎬 Fertig! Dein Video wurde erstellt.", "fr": "🎬 Terminé ! Ta vidéo a été créée.", "it": "🎬 Fatto! Il tuo video è stato creato.", "nl": "🎬 Klaar! Je video is gemaakt.", "es": "🎬 ¡Listo! Tu vídeo se ha creado.", "pt": "🎬 Pronto! Seu vídeo foi criado."},
    "video_failed": {"en": "Could not create the video because of an internal error. Please try again later.", "ru": "Не удалось создать видео из-за внутренней ошибки. Попробуй позже.", "de": "Das Video konnte aufgrund eines internen Fehlers nicht erstellt werden. Bitte versuche es später erneut.", "fr": "Impossible de créer la vidéo en raison d’une erreur interne. Réessaie plus tard.", "it": "Impossibile creare il video a causa di un errore interno. Riprova più tardi.", "nl": "De video kon niet worden gemaakt door een interne fout. Probeer het later opnieuw.", "es": "No se pudo crear el vídeo debido a un error interno. Inténtalo más tarde.", "pt": "Não foi possível criar o vídeo devido a um erro interno. Tente novamente mais tarde."},
    "morning_enabled": {"en": "🌅 Morning greeting enabled in {channel}. It will be posted daily at 09:00 Moscow time.", "ru": "🌅 Утреннее приветствие включено в {channel}. Публикация ежедневно в 09:00 МСК.", "de": "🌅 Morgengruß in {channel} aktiviert. Er wird täglich um 09:00 Uhr Moskauer Zeit veröffentlicht.", "fr": "🌅 Message matinal activé dans {channel}. Publication quotidienne à 09 h, heure de Moscou.", "it": "🌅 Saluto mattutino attivato in {channel}. Pubblicazione ogni giorno alle 09:00, ora di Mosca.", "nl": "🌅 Ochtendgroet ingeschakeld in {channel}. Deze wordt dagelijks om 09:00 uur Moskou-tijd geplaatst.", "es": "🌅 Saludo matutino activado en {channel}. Se publicará cada día a las 09:00, hora de Moscú.", "pt": "🌅 Saudação matinal ativada em {channel}. Será publicada diariamente às 09:00, horário de Moscou."},
    "morning_disabled": {"en": "⛔ The daily morning greeting is disabled.", "ru": "⛔ Ежедневное утреннее приветствие отключено.", "de": "⛔ Der tägliche Morgengruß ist deaktiviert.", "fr": "⛔ Le message matinal quotidien est désactivé.", "it": "⛔ Il saluto mattutino quotidiano è disattivato.", "nl": "⛔ De dagelijkse ochtendgroet is uitgeschakeld.", "es": "⛔ El saludo matutino diario está desactivado.", "pt": "⛔ A saudação matinal diária está desativada."},
    "no_servers": {"en": "PolyLizard is not on any servers yet.", "ru": "PolyLizard пока не состоит ни на одном сервере.", "de": "PolyLizard ist noch auf keinem Server.", "fr": "PolyLizard n’est encore présent sur aucun serveur.", "it": "PolyLizard non è ancora presente in nessun server.", "nl": "PolyLizard staat nog op geen enkele server.", "es": "PolyLizard aún no está en ningún servidor.", "pt": "PolyLizard ainda não está em nenhum servidor."},
    "publish_wrong_server": {"en": "⛔ Choose a text channel from this server.", "ru": "⛔ Выбери текстовый канал этого сервера.", "de": "⛔ Wähle einen Textkanal auf diesem Server.", "fr": "⛔ Choisis un salon textuel de ce serveur.", "it": "⛔ Scegli un canale testuale di questo server.", "nl": "⛔ Kies een tekstkanaal van deze server.", "es": "⛔ Elige un canal de texto de este servidor.", "pt": "⛔ Escolha um canal de texto deste servidor."},
    "publish_invalid_message": {"en": "⛔ The message must contain 1–2000 characters.", "ru": "⛔ Сообщение должно содержать от 1 до 2000 символов.", "de": "⛔ Die Nachricht muss 1–2000 Zeichen enthalten.", "fr": "⛔ Le message doit contenir entre 1 et 2000 caractères.", "it": "⛔ Il messaggio deve contenere da 1 a 2000 caratteri.", "nl": "⛔ Het bericht moet 1–2000 tekens bevatten.", "es": "⛔ El mensaje debe contener entre 1 y 2000 caracteres.", "pt": "⛔ A mensagem deve conter de 1 a 2000 caracteres."},
    "publish_forbidden": {"en": "⛔ The bot does not have permission to post in that channel.", "ru": "⛔ У бота нет прав на публикацию в этом канале.", "de": "⛔ Der Bot hat keine Berechtigung, in diesem Kanal zu posten.", "fr": "⛔ Le bot n’a pas l’autorisation de publier dans ce salon.", "it": "⛔ Il bot non ha il permesso di pubblicare in questo canale.", "nl": "⛔ De bot heeft geen toestemming om in dat kanaal te plaatsen.", "es": "⛔ El bot no tiene permiso para publicar en ese canal.", "pt": "⛔ O bot não tem permissão para publicar nesse canal."},
    "publish_failed": {"en": "⛔ Discord could not publish the message. Please try again.", "ru": "⛔ Discord не смог опубликовать сообщение. Попробуй ещё раз.", "de": "⛔ Discord konnte die Nachricht nicht veröffentlichen. Bitte versuche es erneut.", "fr": "⛔ Discord n’a pas pu publier le message. Réessaie.", "it": "⛔ Discord non è riuscito a pubblicare il messaggio. Riprova.", "nl": "⛔ Discord kon het bericht niet plaatsen. Probeer het opnieuw.", "es": "⛔ Discord no pudo publicar el mensaje. Inténtalo de nuevo.", "pt": "⛔ O Discord não conseguiu publicar a mensagem. Tente novamente."},
    "publish_success": {"en": "✅ Message published in {channel}.", "ru": "✅ Сообщение опубликовано в {channel}.", "de": "✅ Nachricht in {channel} veröffentlicht.", "fr": "✅ Message publiée dans {channel}.", "it": "✅ Messaggio pubblicato in {channel}.", "nl": "✅ Bericht geplaatst in {channel}.", "es": "✅ Mensaje publicado en {channel}.", "pt": "✅ Mensagem publicada em {channel}."},
    "welcome_invalid_length": {"en": "⛔ Welcome text must contain 1–6000 characters.", "ru": "⛔ Текст должен содержать от 1 до 6000 символов.", "de": "⛔ Der Willkommenstext muss 1–6000 Zeichen enthalten.", "fr": "⛔ Le texte de bienvenue doit contenir entre 1 et 6000 caractères.", "it": "⛔ Il testo di benvenuto deve contenere da 1 a 6000 caratteri.", "nl": "⛔ De welkomsttekst moet 1–6000 tekens bevatten.", "es": "⛔ El texto de bienvenida debe contener entre 1 y 6000 caracteres.", "pt": "⛔ O texto de boas-vindas deve conter de 1 a 6000 caracteres."},
    "welcome_language_error": {"en": "Could not detect the language. Run /welcome_set again and select the source language.", "ru": "Не удалось определить язык. Повтори /welcome_set и выбери исходный язык.", "de": "Die Sprache konnte nicht erkannt werden. Führe /welcome_set erneut aus und wähle die Ausgangssprache.", "fr": "Impossible de détecter la langue. Relance /welcome_set et sélectionne la langue source.", "it": "Impossibile rilevare la lingua. Esegui di nuovo /welcome_set e seleziona la lingua di origine.", "nl": "De taal kon niet worden herkend. Voer /welcome_set opnieuw uit en kies de brontaal.", "es": "No se pudo detectar el idioma. Ejecuta /welcome_set de nuevo y selecciona el idioma de origen.", "pt": "Não foi possível detectar o idioma. Execute /welcome_set novamente e selecione o idioma de origem."},
    "welcome_saved": {"en": "✅ Welcome message saved. Source language: **{language}**. The bot will prepare versions in all 8 supported languages when a member joins.", "ru": "✅ Текст приветствия сохранён. Исходный язык: **{language}**. При входе участника бот подготовит версии на всех 8 языках.", "de": "✅ Willkommensnachricht gespeichert. Ausgangssprache: **{language}**. Bei einem Beitritt erstellt der Bot Versionen in allen 8 unterstützten Sprachen.", "fr": "✅ Message de bienvenue enregistrée. Langue source : **{language}**. À l’arrivée d’un membre, le bot préparera les versions dans les 8 langues prises en charge.", "it": "✅ Messaggio di benvenuto salvato. Lingua originale: **{language}**. Quando entra un membro, il bot preparerà le versioni in tutte le 8 lingue supportate.", "nl": "✅ Welkomstbericht opgeslagen. Brontaal: **{language}**. Wanneer een lid toetreedt, maakt de bot versies in alle 8 ondersteunde talen.", "es": "✅ Mensaje de bienvenida guardado. Idioma de origen: **{language}**. Cuando se una un miembro, el bot preparará versiones en los 8 idiomas compatibles.", "pt": "✅ Mensagem de boas-vindas salva. Idioma de origem: **{language}**. Quando um membro entrar, o bot preparará versões nos 8 idiomas compatíveis."},
    "welcome_reset": {"en": "✅ The default welcome message has been restored.", "ru": "✅ Стандартное приветствие восстановлено.", "de": "✅ Die Standard-Willkommensnachricht wurde wiederhergestellt.", "fr": "✅ Le message de bienvenue par défaut a été restauré.", "it": "✅ Il messaggio di benvenuto predefinito è stato ripristinato.", "nl": "✅ Het standaardwelkomstbericht is hersteld.", "es": "✅ Se ha restaurado el mensaje de bienvenida predeterminado.", "pt": "✅ A mensagem de boas-vindas padrão foi restaurada."},
    "welcome_status": {"en": "**Current welcome message:**\n{message}\n**Source language:** {language}\nPlaceholders: {user} — member name; {count} — member count.", "ru": "**Текущий текст приветствия:**\n{message}\n**Исходный язык:** {language}\nПеременные: {user} — имя участника; {count} — количество участников.", "de": "**Aktuelle Willkommensnachricht:**\n{message}\n**Ausgangssprache:** {language}\nPlatzhalter: {user} — Mitgliedsname; {count} — Mitgliederzahl.", "fr": "**Message de bienvenue actuelle :**\n{message}\n**Langue source :** {language}\nVariables : {user} — nom du membre ; {count} — nombre de membres.", "it": "**Messaggio di benvenuto attuale:**\n{message}\n**Lingua originale:** {language}\nSegnaposto: {user} — nome del membro; {count} — numero di membri.", "nl": "**Huidig welkomstbericht:**\n{message}\n**Brontaal:** {language}\nPlaceholders: {user} — naam van het lid; {count} — aantal leden.", "es": "**Mensaje de bienvenida actual:**\n{message}\n**Idioma de origen:** {language}\nMarcadores: {user} — nombre del miembro; {count} — número de miembros.", "pt": "**Mensagem de boas-vindas atual:**\n{message}\n**Idioma de origem:** {language}\nMarcadores: {user} — nome do membro; {count} — número de membros."},
})


UI_TEXT.update({
    "glossary_invalid_length": {"en": "⛔ The term must be 1–80 characters and its translation 1–150 characters.", "ru": "⛔ Термин должен содержать 1–80 символов, перевод — 1–150 символов.", "de": "⛔ Der Begriff muss 1–80 Zeichen und seine Übersetzung 1–150 Zeichen enthalten.", "fr": "⛔ Le terme doit contenir 1 à 80 caractères et sa traduction 1 à 150 caractères.", "it": "⛔ Il termine deve contenere 1–80 caratteri e la traduzione 1–150 caratteri.", "nl": "⛔ De term moet 1–80 tekens bevatten en de vertaling 1–150 tekens.", "es": "⛔ El término debe tener 1–80 caracteres y su traducción 1–150 caracteres.", "pt": "⛔ O termo deve conter 1–80 caracteres e sua tradução 1–150 caracteres."},
    "glossary_same_language": {"en": "⛔ The source and target languages must be different.", "ru": "⛔ Исходный и целевой языки должны различаться.", "de": "⛔ Ausgangs- und Zielsprache müssen unterschiedlich sein.", "fr": "⛔ Les langues source et cible doivent être différentes.", "it": "⛔ La lingua di origine e quella di destinazione devono essere diverse.", "nl": "⛔ De bron- en doeltaal moeten verschillend zijn.", "es": "⛔ Los idiomas de origen y destino deben ser distintos.", "pt": "⛔ Os idiomas de origem e destino devem ser diferentes."},
    "glossary_updated": {"en": "✏️ Updated glossary: **{term}** → **{translation}**.", "ru": "✏️ Термин в словаре обновлён: **{term}** → **{translation}**.", "de": "✏️ Glossareintrag aktualisiert: **{term}** → **{translation}**.", "fr": "✏️ Entrée du glossaire mise à jour : **{term}** → **{translation}**.", "it": "✏️ Voce del glossario aggiornata: **{term}** → **{translation}**.", "nl": "✏️ Woordenlijst bijgewerkt: **{term}** → **{translation}**.", "es": "✏️ Entrada del glosario actualizada: **{term}** → **{translation}**.", "pt": "✏️ Entrada do glossário atualizada: **{term}** → **{translation}**."},
    "glossary_added": {"en": "✅ Added to glossary: **{term}** → **{translation}**.", "ru": "✅ Добавлено в словарь: **{term}** → **{translation}**.", "de": "✅ Zum Glossar hinzugefügt: **{term}** → **{translation}**.", "fr": "✅ Ajouté au glossaire : **{term}** → **{translation}**.", "it": "✅ Aggiunto al glossario: **{term}** → **{translation}**.", "nl": "✅ Toegevoegd aan de woordenlijst: **{term}** → **{translation}**.", "es": "✅ Añadido al glosario: **{term}** → **{translation}**.", "pt": "✅ Adicionado ao glossário: **{term}** → **{translation}**."},
    "glossary_removed": {"en": "🗑️ Removed **{term}** from the glossary.", "ru": "🗑️ Термин **{term}** удалён из словаря.", "de": "🗑️ **{term}** aus dem Glossar entfernt.", "fr": "🗑️ **{term}** supprimé du glossaire.", "it": "🗑️ **{term}** rimosso dal glossario.", "nl": "🗑️ **{term}** verwijderd uit de woordenlijst.", "es": "🗑️ **{term}** eliminado del glosario.", "pt": "🗑️ **{term}** removido do glossário."},
    "glossary_not_found": {"en": "Term **{term}** was not found for that language pair.", "ru": "Термин **{term}** не найден для этой языковой пары.", "de": "Der Begriff **{term}** wurde für dieses Sprachpaar nicht gefunden.", "fr": "Le terme **{term}** est introuvable pour cette paire de langues.", "it": "Il termine **{term}** non è stato trovato per questa coppia di lingue.", "nl": "De term **{term}** is niet gevonden voor dit talenpaar.", "es": "No se encontró el término **{term}** para ese par de idiomas.", "pt": "O termo **{term}** não foi encontrado para esse par de idiomas."},
    "glossary_empty": {"en": "The glossary is empty. Use /glossary_add to add a term.", "ru": "Словарь пуст. Используй /glossary_add, чтобы добавить термин.", "de": "Das Glossar ist leer. Verwende /glossary_add, um einen Begriff hinzuzufügen.", "fr": "Le glossaire est vide. Utilise /glossary_add pour ajouter un terme.", "it": "Il glossario è vuoto. Usa /glossary_add per aggiungere un termine.", "nl": "De woordenlijst is leeg. Gebruik /glossary_add om een term toe te voegen.", "es": "El glosario está vacío. Usa /glossary_add para añadir un término.", "pt": "O glossário está vazio. Use /glossary_add para adicionar um termo."},
    "glossary_title": {"en": "📚 **PolyLizard — server glossary**", "ru": "📚 **PolyLizard — словарь сервера**", "de": "📚 **PolyLizard — Serverglossar**", "fr": "📚 **PolyLizard — glossaire du serveur**", "it": "📚 **PolyLizard — glossario del server**", "nl": "📚 **PolyLizard — serverwoordenlijst**", "es": "📚 **PolyLizard — glosario del servidor**", "pt": "📚 **PolyLizard — glossário do servidor**"},
    "translation_already_enabled": {"en": "Translation into **{language}** is already enabled.", "ru": "Перевод на **{language}** уже включён.", "de": "Die Übersetzung ins **{language}** ist bereits aktiviert.", "fr": "La traduction en **{language}** est déjà activée.", "it": "La traduzione in **{language}** è già attiva.", "nl": "Vertaling naar **{language}** is al ingeschakeld.", "es": "La traducción al **{language}** ya está activada.", "pt": "A tradução para **{language}** já está ativada."},
    "translation_enabled": {"en": "✅ Translation into **{language}** enabled for the whole server.", "ru": "✅ Перевод на **{language}** включён для всего сервера.", "de": "✅ Übersetzung ins **{language}** für den gesamten Server aktiviert.", "fr": "✅ Traduction en **{language}** activée pour tout le serveur.", "it": "✅ Traduzione in **{language}** attivata per l'intero server.", "nl": "✅ Vertaling naar **{language}** ingeschakeld voor de hele server.", "es": "✅ Traducción al **{language}** activada para todo el servidor.", "pt": "✅ Tradução para **{language}** ativada para todo o servidor."},
    "translation_already_disabled": {"en": "Translation into **{language}** is already disabled.", "ru": "Перевод на **{language}** уже отключён.", "de": "Die Übersetzung ins **{language}** ist bereits deaktiviert.", "fr": "La traduction en **{language}** est déjà désactivée.", "it": "La traduzione in **{language}** è già disattivata.", "nl": "Vertaling naar **{language}** is al uitgeschakeld.", "es": "La traducción al **{language}** ya está desactivada.", "pt": "A tradução para **{language}** já está desativada."},
    "translation_disabled": {"en": "⛔ Translation into **{language}** disabled for the whole server.", "ru": "⛔ Перевод на **{language}** отключён для всего сервера.", "de": "⛔ Übersetzung ins **{language}** für den gesamten Server deaktiviert.", "fr": "⛔ Traduction en **{language}** désactivée pour tout le serveur.", "it": "⛔ Traduzione in **{language}** disattivata per l'intero server.", "nl": "⛔ Vertaling naar **{language}** uitgeschakeld voor de hele server.", "es": "⛔ Traducción al **{language}** desactivada para todo el servidor.", "pt": "⛔ Tradução para **{language}** desativada para todo o servidor."},
    "translation_none_enabled": {"en": "No translation languages are enabled. Use /translation_enable.", "ru": "Языки перевода не включены. Используй /translation_enable.", "de": "Es sind keine Übersetzungssprachen aktiviert. Verwende /translation_enable.", "fr": "Aucune langue de traduction n’est activée. Utilise /translation_enable.", "it": "Nessuna lingua di traduzione è attiva. Usa /translation_enable.", "nl": "Er zijn geen vertaaltalen ingeschakeld. Gebruik /translation_enable.", "es": "No hay idiomas de traducción activados. Usa /translation_enable.", "pt": "Nenhum idioma de tradução está ativado. Use /translation_enable."},
    "translation_languages_title": {"en": "🌐 **Enabled for this server:** {flags}\n{names}", "ru": "🌐 **Включены на сервере:** {flags}\n{names}", "de": "🌐 **Auf diesem Server aktiviert:** {flags}\n{names}", "fr": "🌐 **Activées sur ce serveur :** {flags}\n{names}", "it": "🌐 **Attive su questo server:** {flags}\n{names}", "nl": "🌐 **Ingeschakeld op deze server:** {flags}\n{names}", "es": "🌐 **Activados en este servidor:** {flags}\n{names}", "pt": "🌐 **Ativados neste servidor:** {flags}\n{names}"},
    "channel_translation_already_enabled": {"en": "Translations are already enabled in {channel}.", "ru": "Переводы в {channel} уже включены.", "de": "Übersetzungen sind in {channel} bereits aktiviert.", "fr": "Les traductions sont déjà activées dans {channel}.", "it": "Le traduzioni sono già attive in {channel}.", "nl": "Vertalingen zijn al ingeschakeld in {channel}.", "es": "Las traducciones ya están activadas en {channel}.", "pt": "As traduções já estão ativadas em {channel}."},
    "channel_translation_enabled": {"en": "✅ Translations enabled in {channel}.", "ru": "✅ Переводы включены в {channel}.", "de": "✅ Übersetzungen in {channel} aktiviert.", "fr": "✅ Traductions activées dans {channel}.", "it": "✅ Traduzioni attivate in {channel}.", "nl": "✅ Vertalingen ingeschakeld in {channel}.", "es": "✅ Traducciones activadas en {channel}.", "pt": "✅ Traduções ativadas em {channel}."},
    "channel_translation_already_disabled": {"en": "Translations are already disabled in {channel}.", "ru": "Переводы в {channel} уже отключены.", "de": "Übersetzungen sind in {channel} bereits deaktiviert.", "fr": "Les traductions sont déjà désactivées dans {channel}.", "it": "Le traduzioni sono già disattivate in {channel}.", "nl": "Vertalingen zijn al uitgeschakeld in {channel}.", "es": "Las traducciones ya están desactivadas en {channel}.", "pt": "As traduções já estão desativadas em {channel}."},
    "channel_translation_disabled": {"en": "⛔ Translations disabled in {channel}.", "ru": "⛔ Переводы отключены в {channel}.", "de": "⛔ Übersetzungen in {channel} deaktiviert.", "fr": "⛔ Traductions désactivées dans {channel}.", "it": "⛔ Traduzioni disattivate in {channel}.", "nl": "⛔ Vertalingen uitgeschakeld in {channel}.", "es": "⛔ Traducciones desactivadas en {channel}.", "pt": "⛔ Traduções desativadas em {channel}."},
    "translation_channels_none": {"en": "No translation channels are enabled. Use /translation_channel_enable.", "ru": "Каналы с включённым переводом отсутствуют. Используй /translation_channel_enable.", "de": "In keinen Kanälen sind Übersetzungen aktiviert. Verwende /translation_channel_enable.", "fr": "Aucun salon n’a les traductions activées. Utilise /translation_channel_enable.", "it": "Nessun canale ha le traduzioni attive. Usa /translation_channel_enable.", "nl": "Er zijn geen kanalen met vertalingen ingeschakeld. Gebruik /translation_channel_enable.", "es": "No hay canales con traducciones activadas. Usa /translation_channel_enable.", "pt": "Nenhum canal está com traduções ativadas. Use /translation_channel_enable."},
    "translation_channels_title": {"en": "🌐 **Translation is enabled in:**", "ru": "🌐 **Перевод включён в каналах:**", "de": "🌐 **Übersetzungen sind in folgenden Kanälen aktiviert:**", "fr": "🌐 **Les traductions sont activées dans :**", "it": "🌐 **Le traduzioni sono attive nei canali:**", "nl": "🌐 **Vertalingen zijn ingeschakeld in:**", "es": "🌐 **Las traducciones están activadas en:**", "pt": "🌐 **As traduções estão ativadas em:**"},
})


UI_TEXT.update({
    "translation_cache_cleared": {"en": "🧹 Translation cache cleared. Removed entries: {count}. Server settings were not changed.", "ru": "🧹 Кэш переводов очищен. Удалено записей: {count}. Настройки сервера не изменены.", "de": "🧹 Übersetzungscache geleert. Entfernte Einträge: {count}. Servereinstellungen wurden nicht geändert.", "fr": "🧹 Cache des traductions vidé. Entrées supprimées : {count}. Les paramètres du serveur n’ont pas été modifiés.", "it": "🧹 Cache delle traduzioni svuotata. Voci rimosse: {count}. Le impostazioni del server non sono state modificate.", "nl": "🧹 Vertaalcache gewist. Verwijderde items: {count}. Serverinstellingen zijn niet gewijzigd.", "es": "🧹 Caché de traducciones borrada. Entradas eliminadas: {count}. La configuración del servidor no ha cambiado.", "pt": "🧹 Cache de traduções limpa. Entradas removidas: {count}. As configurações do servidor não foram alteradas."},
    "channel_not_selected": {"en": "channel not selected", "ru": "канал не выбран", "de": "kein Kanal ausgewählt", "fr": "aucun salon sélectionné", "it": "nessun canale selezionato", "nl": "geen kanaal geselecteerd", "es": "ningún canal seleccionado", "pt": "nenhum canal selecionado"},
    "morning_status_enabled": {"en": "🌅 **Morning greeting: enabled**\nChannel: {channel}\nSchedule: daily at 09:00 Moscow time.", "ru": "🌅 **Утреннее приветствие: включено**\nКанал: {channel}\nРасписание: ежедневно в 09:00 МСК.", "de": "🌅 **Morgengruß: aktiviert**\nKanal: {channel}\nZeitplan: täglich um 09:00 Uhr Moskauer Zeit.", "fr": "🌅 **Message matinal : activé**\nSalon : {channel}\nHoraire : tous les jours à 09 h, heure de Moscou.", "it": "🌅 **Saluto mattutino: attivato**\nCanale: {channel}\nOrario: ogni giorno alle 09:00, ora di Mosca.", "nl": "🌅 **Ochtendgroet: ingeschakeld**\nKanaal: {channel}\nSchema: dagelijks om 09:00 uur Moskou-tijd.", "es": "🌅 **Saludo matutino: activado**\nCanal: {channel}\nHorario: todos los días a las 09:00, hora de Moscú.", "pt": "🌅 **Saudação matinal: ativada**\nCanal: {channel}\nHorário: diariamente às 09:00, horário de Moscou."},
    "morning_status_disabled": {"en": "Morning greeting is disabled. Use /community_enable to enable it.", "ru": "Утреннее приветствие отключено. Используй /community_enable, чтобы включить его.", "de": "Der Morgengruß ist deaktiviert. Verwende /community_enable, um ihn zu aktivieren.", "fr": "Le message matinal est désactivé. Utilise /community_enable pour l’activer.", "it": "Il saluto mattutino è disattivato. Usa /community_enable per attivarlo.", "nl": "De ochtendgroet is uitgeschakeld. Gebruik /community_enable om deze in te schakelen.", "es": "El saludo matutino está desactivado. Usa /community_enable para activarlo.", "pt": "A saudação matinal está desativada. Use /community_enable para ativá-la."},
    "server_member_count": {"en": "Members", "ru": "Участников", "de": "Mitglieder", "fr": "Membres", "it": "Membri", "nl": "Leden", "es": "Miembros", "pt": "Membros"},
    "unknown_value": {"en": "unknown", "ru": "неизвестно", "de": "unbekannt", "fr": "inconnu", "it": "sconosciuto", "nl": "onbekend", "es": "desconocido", "pt": "desconhecido"},
    "server_list_header": {"en": "🌐 **PolyLizard — server list**\nTotal servers: **{count}**", "ru": "🌐 **PolyLizard — список серверов**\nВсего серверов: **{count}**", "de": "🌐 **PolyLizard — Serverliste**\nServer insgesamt: **{count}**", "fr": "🌐 **PolyLizard — liste des serveurs**\nNombre total de serveurs : **{count}**", "it": "🌐 **PolyLizard — elenco dei server**\nServer totali: **{count}**", "nl": "🌐 **PolyLizard — serverlijst**\nTotaal aantal servers: **{count}**", "es": "🌐 **PolyLizard — lista de servidores**\nServidores en total: **{count}**", "pt": "🌐 **PolyLizard — lista de servidores**\nTotal de servidores: **{count}**"},
})


UI_TEXT.update({
    "gold_coins": {"en": "Gold Coins", "ru": "Золотые монеты", "de": "Goldmünzen", "fr": "Pièces d’or", "it": "Monete d’oro", "nl": "Gouden munten", "es": "Monedas de oro", "pt": "Moedas de ouro"},
    "gold_coin_reward": {"en": "Gold Coin", "ru": "золотая монета", "de": "Goldmünze", "fr": "pièce d’or", "it": "moneta d’oro", "nl": "gouden munt", "es": "moneda de oro", "pt": "moeda de ouro"},
})
