import { StatusBar } from 'expo-status-bar';
import { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  FlatList,
  Linking,
  Pressable,
  RefreshControl,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';

import { fetchFeed, type Topic } from './api';

const SOURCE_NAMES: Record<string, string> = { hacker_news: 'Hacker News' };

function TopicCard({ topic }: { topic: Topic }) {
  const sources = topic.sources.map((source) => SOURCE_NAMES[source] ?? source);
  return (
    <Pressable
      accessibilityRole="link"
      onPress={() => Linking.openURL(topic.url)}
      style={({ pressed }) => [styles.card, pressed && styles.pressed]}
    >
      <Text style={styles.cardTitle}>{topic.title}</Text>
      <Text style={styles.text}>{topic.what_it_is}</Text>
      <Text style={styles.label}>Why people talk about it</Text>
      <Text style={styles.text}>{topic.why_people_talk}</Text>
      <Text style={styles.sources}>{sources.join(' · ')}</Text>
    </Pressable>
  );
}

function ErrorMessage({ message, onRetry }: { message: string; onRetry: () => void }) {
  return (
    <View style={styles.error} accessibilityRole="alert">
      <Text style={styles.errorText}>{message}</Text>
      <Pressable accessibilityRole="button" onPress={onRetry} style={styles.button}>
        <Text style={styles.buttonText}>Try again</Text>
      </Pressable>
    </View>
  );
}

function FeedScreen() {
  const [topics, setTopics] = useState<Topic[]>(); // undefined until the first load works
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  async function loadFeed() {
    setIsLoading(true);
    try {
      setTopics(await fetchFeed());
      setError(null);
    } catch (reason) {
      // Topics already on the screen stay there.
      setError(reason instanceof Error ? reason.message : 'Something went wrong');
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    loadFeed();
  }, []);

  return (
    <SafeAreaView style={styles.screen} edges={['top', 'left', 'right']}>
      <Text style={styles.heading} accessibilityRole="header">
        Keep Posted
      </Text>
      {error && <ErrorMessage message={error} onRetry={loadFeed} />}
      {isLoading && !topics ? (
        <ActivityIndicator size="large" style={styles.spinner} accessibilityLabel="Loading" />
      ) : (
        <FlatList
          data={topics}
          keyExtractor={(topic) => String(topic.id)}
          renderItem={({ item }) => <TopicCard topic={item} />}
          contentContainerStyle={styles.list}
          refreshControl={<RefreshControl refreshing={isLoading} onRefresh={loadFeed} />}
          ListEmptyComponent={
            topics ? (
              <Text style={styles.empty}>
                No topics yet. Run the pipeline, then pull down to refresh.
              </Text>
            ) : undefined
          }
        />
      )}
      <StatusBar style="dark" />
    </SafeAreaView>
  );
}

export default function App() {
  return (
    <SafeAreaProvider>
      <FeedScreen />
    </SafeAreaProvider>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: '#f4f4f5' },
  heading: { fontSize: 32, fontWeight: '700', color: '#18181b', padding: 16 },
  spinner: { marginTop: 48 },
  list: { paddingHorizontal: 16, paddingBottom: 32, gap: 12 },
  card: { backgroundColor: '#ffffff', borderRadius: 12, padding: 16 },
  pressed: { opacity: 0.6 },
  cardTitle: { fontSize: 18, fontWeight: '600', color: '#18181b', marginBottom: 6 },
  label: { fontSize: 13, fontWeight: '600', color: '#52525b', marginTop: 12, marginBottom: 2 },
  text: { fontSize: 15, lineHeight: 21, color: '#27272a' },
  sources: { fontSize: 13, color: '#52525b', marginTop: 12 },
  empty: { fontSize: 15, color: '#52525b', textAlign: 'center', marginTop: 48 },
  error: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    backgroundColor: '#fee2e2',
    borderRadius: 12,
    marginHorizontal: 16,
    marginBottom: 12,
    paddingLeft: 16,
  },
  errorText: { flex: 1, fontSize: 15, color: '#7f1d1d' },
  button: { minHeight: 44, justifyContent: 'center', paddingHorizontal: 16 },
  buttonText: { fontSize: 15, fontWeight: '600', color: '#7f1d1d' },
});
