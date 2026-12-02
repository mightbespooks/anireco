export const openAniListPage = (id: number) => {
    if (!id) return;
    window.open(`https://anilist.co/anime/${id}`, '_blank', 'noopener,noreferrer');
};