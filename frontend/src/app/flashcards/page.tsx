"use client";

import { useState } from "react";
import { DeckManager } from "@/components/flashcard/DeckManager";
import { FlashcardReview } from "@/components/flashcard/FlashcardReview";
import { VocabularyList } from "@/components/flashcard/VocabularyList";
import { cn } from "@/lib/utils";

type Tab = "decks" | "vocabulary";

interface Deck {
  id: string;
  name: string;
  description: string | null;
  language_code: string;
  card_count: number;
  due_count: number;
  created_at: string;
}

interface Flashcard {
  id: string;
  deck_id: string;
  vocabulary_id: string | null;
  front: string;
  back: string;
  example: string | null;
}

export default function FlashcardsPage() {
  const [tab, setTab] = useState<Tab>("decks");
  const [reviewState, setReviewState] = useState<{
    deck: Deck;
    cards: Flashcard[];
  } | null>(null);

  const handleStudy = (deck: Deck, cards: Flashcard[]) => {
    setReviewState({ deck, cards });
  };

  const handleExitReview = () => {
    setReviewState(null);
  };

  // Full-screen review mode
  if (reviewState) {
    return (
      <div className="h-screen">
        <FlashcardReview
          cards={reviewState.cards}
          deckId={reviewState.deck.id}
          onComplete={handleExitReview}
          onExit={handleExitReview}
        />
      </div>
    );
  }

  return (
    <main className="flex flex-col h-full bg-zinc-950 text-white">
      {/* Page header */}
      <div className="px-6 pt-5 pb-0 border-b border-zinc-800">
        <h1 className="text-xl font-bold mb-4">Flashcard & Kosakata</h1>

        {/* Tab bar */}
        <div className="flex gap-1">
          {(["decks", "vocabulary"] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={cn(
                "px-4 py-2 text-sm font-medium rounded-t-lg transition-colors border-b-2",
                tab === t
                  ? "text-yellow-400 border-yellow-400 bg-zinc-800"
                  : "text-zinc-500 border-transparent hover:text-zinc-300",
              )}
            >
              {t === "decks" ? "Deck" : "Kosakata"}
            </button>
          ))}
        </div>
      </div>

      {/* Tab content */}
      <div className="flex-1 overflow-y-auto">
        {tab === "decks" ? (
          <DeckManager onStudy={handleStudy} />
        ) : (
          <VocabularyList />
        )}
      </div>
    </main>
  );
}
